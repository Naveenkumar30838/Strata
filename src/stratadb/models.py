from pydantic import BaseModel, Field


LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


class ConnectionConfig(BaseModel):
    engine: str = "MySQL"
    mode: str = "Cloud"
    host: str
    port: int = 3306
    user: str
    password: str = ""
    database: str
    use_ssl: bool = True
    ca_path: str = ""

    def normalized_host(self) -> str:
        host = self.host.strip().lower()
        return "127.0.0.1" if host in LOCAL_HOSTS else host

    def identity_key(self) -> tuple[str, str, int, str]:
        return (
            self.engine.strip().lower(),
            self.normalized_host(),
            int(self.port),
            self.database.strip(),
        )


class MigrationOptions(BaseModel):
    drop_existing: bool = True
    copy_views: bool = True
    copy_triggers: bool = True
    batch_size: int = Field(default=1000, ge=100, le=20000)


class MigrationRequest(BaseModel):
    source: ConnectionConfig
    destination: ConnectionConfig
    options: MigrationOptions = Field(default_factory=MigrationOptions)


class UriParseRequest(BaseModel):
    engine: str = "MySQL"
    uri: str