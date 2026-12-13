from typing import Type

from stratadb.engines.base import DatabaseEngine
from stratadb.engines.mysql_engine import MySQLEngine


ENGINE_REGISTRY: dict[str, Type[DatabaseEngine]] = {
    MySQLEngine.name: MySQLEngine,
}


def get_engine_class(name: str) -> Type[DatabaseEngine]:
    if name not in ENGINE_REGISTRY:
        raise ValueError(f"Unsupported database engine: {name}")
    return ENGINE_REGISTRY[name]


def available_engines() -> list[str]:
    return list(ENGINE_REGISTRY.keys())


def list_engine_metadata() -> list[dict]:
    active = [
        {
            "name": cls.name,
            "category": cls.category,
            "default_port": cls.default_port,
            "default_local_user": cls.default_local_user,
            "uri_placeholder": cls.uri_placeholder,
            "enabled": True,
            "stage": 1,
        }
        for cls in ENGINE_REGISTRY.values()
    ]
    planned = [
        {"name": "PostgreSQL", "category": "relational", "default_port": 5432, "enabled": False, "stage": 2},
        {"name": "SQLite", "category": "relational", "default_port": 0, "enabled": False, "stage": 2},
        {"name": "MongoDB", "category": "nosql", "default_port": 27017, "enabled": False, "stage": 3},
    ]
    return active + planned