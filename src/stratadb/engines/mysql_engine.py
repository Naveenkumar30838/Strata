import re
import ssl
from typing import Callable, Iterator
from urllib.parse import parse_qs, unquote, urlparse

import pymysql
from pymysql.cursors import SSCursor

from stratadb.engines.base import DatabaseEngine
from stratadb.models import LOCAL_HOSTS, ConnectionConfig


DEFINER_PATTERN = re.compile(
    r"\s+DEFINER\s*=\s*(?:`[^`]*`|[^\s@]+)@(?:`[^`]*`|[^\s]+)",
    re.IGNORECASE,
)


def quote_ident(name: str) -> str:
    return f"`{name.replace('`', '``')}`"


def strip_definer(sql: str) -> str:
    return DEFINER_PATTERN.sub("", sql)


def build_ssl_context(use_ssl: bool, ca_path: str) -> ssl.SSLContext | None:
    if not use_ssl:
        return None

    cleaned_ca = ca_path.strip()
    if cleaned_ca:
        return ssl.create_default_context(cafile=cleaned_ca)

    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


class MySQLEngine(DatabaseEngine):
    name = "MySQL"
    category = "relational"
    default_port = 3306
    default_local_user = "root"
    uri_placeholder = "mysql://user:pass@host:3306/dbname?ssl-mode=REQUIRED"

    def __init__(self, cfg: ConnectionConfig):
        super().__init__(cfg)
        self.meta_conn: pymysql.Connection | None = None
        self.stream_conn: pymysql.Connection | None = None

    @classmethod
    def _connect(
        cls,
        cfg: ConnectionConfig,
        include_db: bool = True,
        cursorclass=None,
    ) -> pymysql.Connection:
        kwargs = {
            "host": cfg.host.strip(),
            "port": int(cfg.port),
            "user": cfg.user.strip(),
            "password": cfg.password,
            "charset": "utf8mb4",
            "connect_timeout": 15,
            "read_timeout": 120,
            "write_timeout": 120,
            "autocommit": False,
        }

        if include_db and cfg.database.strip():
            kwargs["database"] = cfg.database.strip()

        ssl_ctx = build_ssl_context(cfg.use_ssl, cfg.ca_path)
        if ssl_ctx is not None:
            kwargs["ssl"] = ssl_ctx

        if cursorclass is not None:
            kwargs["cursorclass"] = cursorclass

        return pymysql.connect(**kwargs)

    @classmethod
    def parse_uri(cls, uri: str) -> ConnectionConfig:
        cleaned = uri.strip()
        if not cleaned:
            raise ValueError("Connection URI is empty.")

        if "://" not in cleaned:
            cleaned = "mysql://" + cleaned

        parsed = urlparse(cleaned)
        if not parsed.hostname:
            raise ValueError("Could not read a valid hostname from the URI.")

        is_local = parsed.hostname.lower() in LOCAL_HOSTS
        query = parse_qs(parsed.query)
        ssl_mode = (query.get("ssl-mode") or query.get("sslmode") or [""])[0].upper()
        ssl_flag = (query.get("ssl") or [""])[0].lower()

        if ssl_mode in ("DISABLED", "FALSE", "0") or ssl_flag in ("false", "0", "disabled"):
            use_ssl = False
        elif ssl_mode in ("REQUIRED", "VERIFY_CA", "VERIFY_IDENTITY", "PREFERRED") or ssl_flag in ("true", "1"):
            use_ssl = True
        else:
            use_ssl = not is_local

        return ConnectionConfig(
            engine=cls.name,
            mode="Local" if is_local else "Cloud",
            host=parsed.hostname,
            port=parsed.port or cls.default_port,
            user=unquote(parsed.username or ""),
            password=unquote(parsed.password or ""),
            database=unquote(parsed.path.lstrip("/")),
            use_ssl=use_ssl,
        )

    @classmethod
    def test_connection(cls, cfg: ConnectionConfig) -> str:
        try:
            conn = cls._connect(cfg, include_db=True)
            try:
                with conn.cursor() as cur:
                    cur.execute("SELECT VERSION()")
                    version = cur.fetchone()[0]
                    cur.execute("SHOW FULL TABLES WHERE Table_type = 'BASE TABLE'")
                    table_count = len(cur.fetchall())
                return f"Connected ({cfg.mode}) — MySQL {version} ({table_count} tables)"
            finally:
                conn.close()
        except pymysql.err.OperationalError as err:
            if err.args and err.args[0] == 1049 and cfg.database.strip():
                conn = cls._connect(cfg, include_db=False)
                try:
                    with conn.cursor() as cur:
                        cur.execute("SELECT VERSION()")
                        version = cur.fetchone()[0]
                    return (
                        f"Connected ({cfg.mode}) — MySQL {version} "
                        f"(database '{cfg.database}' will be created)"
                    )
                finally:
                    conn.close()
            raise

    def connect_source(self) -> None:
        self.meta_conn = self._connect(self.cfg, include_db=True)
        with self.meta_conn.cursor() as cur:
            # Clear ANSI_QUOTES so SHOW CREATE TABLE/VIEW outputs standard backticks.
            cur.execute("SET SESSION sql_mode = ''")
            cur.execute("SET SESSION sql_quote_show_create = 1")
        self.stream_conn = self._connect(self.cfg, include_db=True, cursorclass=SSCursor)

    def connect_destination(self, log: Callable[[str], None]) -> None:
        try:
            self.meta_conn = self._connect(self.cfg, include_db=True)
        except pymysql.err.OperationalError as err:
            if err.args and err.args[0] == 1049:
                log(f"Destination database '{self.cfg.database}' not found. Creating it...")
                root_conn = self._connect(self.cfg, include_db=False)
                try:
                    with root_conn.cursor() as cur:
                        cur.execute(
                            f"CREATE DATABASE IF NOT EXISTS {quote_ident(self.cfg.database)} "
                            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                        )
                    root_conn.commit()
                finally:
                    root_conn.close()
                self.meta_conn = self._connect(self.cfg, include_db=True)
            else:
                raise

    def close(self) -> None:
        for conn in (self.stream_conn, self.meta_conn):
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
        self.stream_conn = None
        self.meta_conn = None

    def list_tables(self) -> list[str]:
        with self.meta_conn.cursor() as cur:
            cur.execute("SHOW FULL TABLES WHERE Table_type = 'BASE TABLE'")
            return [row[0] for row in cur.fetchall()]

    def list_views(self) -> list[str]:
        with self.meta_conn.cursor() as cur:
            cur.execute("SHOW FULL TABLES WHERE Table_type = 'VIEW'")
            return [row[0] for row in cur.fetchall()]

    def list_triggers(self) -> list[str]:
        with self.meta_conn.cursor() as cur:
            cur.execute("SHOW TRIGGERS")
            return [row[0] for row in cur.fetchall()]

    def get_table_ddl(self, table_name: str) -> str:
        with self.meta_conn.cursor() as cur:
            cur.execute(f"SHOW CREATE TABLE {quote_ident(table_name)}")
            return cur.fetchone()[1]

    def get_view_ddl(self, view_name: str) -> str:
        with self.meta_conn.cursor() as cur:
            cur.execute(f"SHOW CREATE VIEW {quote_ident(view_name)}")
            return strip_definer(cur.fetchone()[1])

    def get_trigger_ddl(self, trigger_name: str) -> str:
        with self.meta_conn.cursor() as cur:
            cur.execute(f"SHOW CREATE TRIGGER {quote_ident(trigger_name)}")
            return strip_definer(cur.fetchone()[2])

    def get_insertable_columns(self, table_name: str) -> list[str]:
        with self.meta_conn.cursor() as cur:
            cur.execute(
                """
                SELECT COLUMN_NAME
                FROM INFORMATION_SCHEMA.COLUMNS
                WHERE TABLE_SCHEMA = %s
                  AND TABLE_NAME = %s
                  AND EXTRA NOT LIKE '%%GENERATED%%'
                ORDER BY ORDINAL_POSITION
                """,
                (self.cfg.database.strip(), table_name),
            )
            return [row[0] for row in cur.fetchall()]

    def count_rows(self, table_name: str) -> int:
        with self.meta_conn.cursor() as cur:
            cur.execute(f"SELECT COUNT(*) FROM {quote_ident(table_name)}")
            return int(cur.fetchone()[0])

    def stream_rows(
        self,
        table_name: str,
        columns: list[str],
        batch_size: int,
    ) -> Iterator[list[tuple]]:
        col_select = ", ".join(quote_ident(col) for col in columns)
        sql = f"SELECT {col_select} FROM {quote_ident(table_name)}"
        with self.stream_conn.cursor() as cur:
            cur.execute(sql)
            while True:
                batch = cur.fetchmany(batch_size)
                if not batch:
                    break
                yield list(batch)

    def prepare_destination(self) -> None:
        with self.meta_conn.cursor() as cur:
            cur.execute("SET FOREIGN_KEY_CHECKS = 0")
            cur.execute("SET UNIQUE_CHECKS = 0")
            cur.execute("SET SQL_MODE = 'NO_AUTO_VALUE_ON_ZERO'")
        self.meta_conn.commit()

    def restore_destination(self) -> None:
        if self.meta_conn is None:
            return
        try:
            with self.meta_conn.cursor() as cur:
                cur.execute("SET FOREIGN_KEY_CHECKS = 1")
                cur.execute("SET UNIQUE_CHECKS = 1")
            self.meta_conn.commit()
        except Exception:
            pass

    def drop_all_objects(self, log: Callable[[str], None]) -> None:
        views = self.list_views()
        tables = self.list_tables()
        if not views and not tables:
            log("Destination database is already empty.")
            return

        log(f"Clearing destination: {len(tables)} table(s) and {len(views)} view(s)...")
        with self.meta_conn.cursor() as cur:
            for view_name in views:
                cur.execute(f"DROP VIEW IF EXISTS {quote_ident(view_name)}")
            for table_name in tables:
                cur.execute(f"DROP TABLE IF EXISTS {quote_ident(table_name)}")
        self.meta_conn.commit()

    def create_table_from_ddl(
        self,
        table_name: str,
        ddl: str,
        drop_first: bool,
    ) -> None:
        with self.meta_conn.cursor() as cur:
            if drop_first:
                cur.execute(f"DROP TABLE IF EXISTS {quote_ident(table_name)}")
            cur.execute(ddl)
        self.meta_conn.commit()

    def insert_batch(
        self,
        table_name: str,
        columns: list[str],
        rows: list[tuple],
    ) -> None:
        col_insert = ", ".join(quote_ident(c).replace("%", "%%") for c in columns)
        placeholders = ", ".join(["%s"] * len(columns))
        safe_table = quote_ident(table_name).replace("%", "%%")
        sql = f"INSERT INTO {safe_table} ({col_insert}) VALUES ({placeholders})"

        with self.meta_conn.cursor() as cur:
            cur.executemany(sql, rows)
        self.meta_conn.commit()

    def create_view_from_ddl(self, view_name: str, ddl: str) -> None:
        with self.meta_conn.cursor() as cur:
            cur.execute(f"DROP VIEW IF EXISTS {quote_ident(view_name)}")
            cur.execute(ddl)
        self.meta_conn.commit()

    def create_trigger_from_ddl(self, trigger_name: str, ddl: str) -> None:
        with self.meta_conn.cursor() as cur:
            cur.execute(f"DROP TRIGGER IF EXISTS {quote_ident(trigger_name)}")
            cur.execute(ddl)
        self.meta_conn.commit()