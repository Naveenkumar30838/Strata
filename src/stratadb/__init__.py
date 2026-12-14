import threading
from typing import Callable

from stratadb.core.runner import run_migration
from stratadb.engines import available_engines, get_engine_class
from stratadb.models import ConnectionConfig, MigrationOptions

__version__ = "0.1.1"

__all__ = [
    "__version__",
    "ConnectionConfig",
    "MigrationOptions",
    "available_engines",
    "parse_uri",
    "test_connection",
    "migrate",
]


def parse_uri(uri: str, engine: str = "MySQL") -> ConnectionConfig:
    engine_cls = get_engine_class(engine)
    return engine_cls.parse_uri(uri)


def test_connection(config: ConnectionConfig | str, engine: str = "MySQL") -> str:
    cfg = parse_uri(config, engine=engine) if isinstance(config, str) else config
    engine_cls = get_engine_class(cfg.engine)
    return engine_cls.test_connection(cfg)


def migrate(
    source: ConnectionConfig | str,
    destination: ConnectionConfig | str,
    options: MigrationOptions | None = None,
    engine: str = "MySQL",
    on_log: Callable[[str], None] | None = None,
    on_progress: Callable[[float, str], None] | None = None,
    cancel_event: threading.Event | None = None,
) -> None:
    src_cfg = parse_uri(source, engine=engine) if isinstance(source, str) else source
    dst_cfg = parse_uri(destination, engine=engine) if isinstance(destination, str) else destination

    run_migration(
        src_cfg=src_cfg,
        dst_cfg=dst_cfg,
        options=options or MigrationOptions(),
        on_log=on_log or (lambda _msg: None),
        on_progress=on_progress or (lambda _val, _txt: None),
        cancel_event=cancel_event or threading.Event(),
    )