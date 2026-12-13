import threading
from typing import Callable

from stratadb.engines import get_engine_class
from stratadb.engines.base import DatabaseEngine
from stratadb.models import ConnectionConfig, MigrationOptions


def _migrate_views_same_engine(
    src: DatabaseEngine,
    dst: DatabaseEngine,
    views: list[str],
    on_log: Callable[[str], None],
    cancel_event: threading.Event,
) -> None:
    if not views:
        return

    on_log(f"Migrating {len(views)} view(s)...")
    ddl_map: dict[str, str] = {}
    for view_name in views:
        if cancel_event.is_set():
            return
        ddl_map[view_name] = src.get_view_ddl(view_name)

    remaining = list(views)
    while remaining:
        if cancel_event.is_set():
            return

        next_round = []
        last_error = None
        progressed = False

        for view_name in remaining:
            try:
                dst.create_view_from_ddl(view_name, ddl_map[view_name])
                on_log(f"  Created view: {view_name}")
                progressed = True
            except Exception as exc:
                next_round.append(view_name)
                last_error = (view_name, exc)

        if not progressed and next_round:
            failed_name, exc = last_error
            raise RuntimeError(f"Failed creating view '{failed_name}': {exc}") from exc

        remaining = next_round


def _migrate_triggers_same_engine(
    src: DatabaseEngine,
    dst: DatabaseEngine,
    on_log: Callable[[str], None],
    cancel_event: threading.Event,
) -> None:
    triggers = src.list_triggers()
    if not triggers:
        return

    on_log(f"Migrating {len(triggers)} trigger(s)...")
    for trigger_name in triggers:
        if cancel_event.is_set():
            return
        ddl = src.get_trigger_ddl(trigger_name)
        dst.create_trigger_from_ddl(trigger_name, ddl)
        on_log(f"  Created trigger: {trigger_name}")


def run_migration(
    src_cfg: ConnectionConfig,
    dst_cfg: ConnectionConfig,
    options: MigrationOptions,
    on_log: Callable[[str], None],
    on_progress: Callable[[float, str], None],
    cancel_event: threading.Event,
) -> None:
    if src_cfg.identity_key() == dst_cfg.identity_key():
        raise ValueError("Source and destination point to the exact same database.")

    if src_cfg.engine != dst_cfg.engine:
        raise NotImplementedError(
            f"Cross-engine migration ({src_cfg.engine} -> {dst_cfg.engine}) "
            "is scheduled for Stage 2/3."
        )

    src = get_engine_class(src_cfg.engine)(src_cfg)
    dst = get_engine_class(dst_cfg.engine)(dst_cfg)

    on_progress(0.0, "Connecting to servers...")
    on_log(
        f"Connecting to source [{src_cfg.engine} / {src_cfg.mode}]: "
        f"{src_cfg.host}:{src_cfg.port}/{src_cfg.database}"
    )
    src.connect_source()

    try:
        on_log(
            f"Connecting to destination [{dst_cfg.engine} / {dst_cfg.mode}]: "
            f"{dst_cfg.host}:{dst_cfg.port}/{dst_cfg.database}"
        )
        dst.connect_destination(on_log)

        tables = src.list_tables()
        views = src.list_views()

        on_log(f"Found {len(tables)} table(s) and {len(views)} view(s) in source.")
        if not tables and not views:
            on_progress(1.0, "Nothing to migrate.")
            on_log("Source database has no tables or views.")
            return

        dst.prepare_destination()

        if options.drop_existing:
            dst.drop_all_objects(on_log)

        total_steps = max(len(tables), 1)

        for idx, table_name in enumerate(tables):
            if cancel_event.is_set():
                on_log("Migration cancelled by user.")
                return

            on_log(f"[{idx + 1}/{len(tables)}] Moving table '{table_name}'...")
            on_progress(idx / total_steps, f"Creating table {table_name}...")

            ddl = src.get_table_ddl(table_name)
            dst.create_table_from_ddl(table_name, ddl, drop_first=options.drop_existing)

            columns = src.get_insertable_columns(table_name)
            expected_rows = src.count_rows(table_name)

            if expected_rows == 0:
                on_log(f"  Table '{table_name}' is empty (schema copied).")
                on_progress((idx + 1) / total_steps, f"Copied {table_name} (0 rows)")
                continue

            copied_rows = 0
            for batch in src.stream_rows(table_name, columns, options.batch_size):
                if cancel_event.is_set():
                    on_log("Migration cancelled by user.")
                    return

                dst.insert_batch(table_name, columns, batch)
                copied_rows += len(batch)

                table_fraction = min(copied_rows / expected_rows, 1.0)
                overall = (idx + table_fraction) / total_steps
                on_progress(
                    overall,
                    f"{table_name}: {copied_rows:,} / {expected_rows:,} rows",
                )

            dest_rows = dst.count_rows(table_name)
            if dest_rows == expected_rows:
                on_log(f"  Verified '{table_name}': {dest_rows:,} rows copied.")
            else:
                on_log(
                    f"  Warning on '{table_name}': source had {expected_rows:,} rows, "
                    f"destination has {dest_rows:,}."
                )

        if options.copy_views and not cancel_event.is_set():
            on_progress(0.96, "Migrating views...")
            _migrate_views_same_engine(src, dst, views, on_log, cancel_event)

        if options.copy_triggers and not cancel_event.is_set():
            on_progress(0.98, "Migrating triggers...")
            _migrate_triggers_same_engine(src, dst, on_log, cancel_event)

        if not cancel_event.is_set():
            on_progress(1.0, "Migration completed successfully.")
            on_log("All done. Migration finished cleanly.")
    finally:
        dst.restore_destination()
        src.close()
        dst.close()