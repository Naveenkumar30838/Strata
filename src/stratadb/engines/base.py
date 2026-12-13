from abc import ABC, abstractmethod
from typing import Callable, Iterator

from stratadb.models import ConnectionConfig


class DatabaseEngine(ABC):
    name: str = ""
    category: str = "relational"
    default_port: int = 0
    default_local_user: str = "root"
    uri_placeholder: str = ""

    def __init__(self, cfg: ConnectionConfig):
        self.cfg = cfg

    @classmethod
    @abstractmethod
    def parse_uri(cls, uri: str) -> ConnectionConfig:
        pass

    @classmethod
    @abstractmethod
    def test_connection(cls, cfg: ConnectionConfig) -> str:
        pass

    @abstractmethod
    def connect_source(self) -> None:
        pass

    @abstractmethod
    def connect_destination(self, log: Callable[[str], None]) -> None:
        pass

    @abstractmethod
    def close(self) -> None:
        pass

    @abstractmethod
    def list_tables(self) -> list[str]:
        pass

    @abstractmethod
    def list_views(self) -> list[str]:
        pass

    @abstractmethod
    def list_triggers(self) -> list[str]:
        pass

    @abstractmethod
    def get_table_ddl(self, table_name: str) -> str:
        pass

    @abstractmethod
    def get_view_ddl(self, view_name: str) -> str:
        pass

    @abstractmethod
    def get_trigger_ddl(self, trigger_name: str) -> str:
        pass

    @abstractmethod
    def get_insertable_columns(self, table_name: str) -> list[str]:
        pass

    @abstractmethod
    def count_rows(self, table_name: str) -> int:
        pass

    @abstractmethod
    def stream_rows(
        self,
        table_name: str,
        columns: list[str],
        batch_size: int,
    ) -> Iterator[list[tuple]]:
        pass

    @abstractmethod
    def prepare_destination(self) -> None:
        pass

    @abstractmethod
    def restore_destination(self) -> None:
        pass

    @abstractmethod
    def drop_all_objects(self, log: Callable[[str], None]) -> None:
        pass

    @abstractmethod
    def create_table_from_ddl(
        self,
        table_name: str,
        ddl: str,
        drop_first: bool,
    ) -> None:
        pass

    @abstractmethod
    def insert_batch(
        self,
        table_name: str,
        columns: list[str],
        rows: list[tuple],
    ) -> None:
        pass

    @abstractmethod
    def create_view_from_ddl(self, view_name: str, ddl: str) -> None:
        pass

    @abstractmethod
    def create_trigger_from_ddl(self, trigger_name: str, ddl: str) -> None:
        pass