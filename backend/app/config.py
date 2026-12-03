from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Reads values from the .env file or from real environment variables."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DATABASE_URL: str = "mysql+pymysql://root:secret@127.0.0.1:3308/authdb?charset=utf8mb4"
    MONGO_URI: str = "mongodb://127.0.0.1:27018"
    MONGO_DB: str = "authdb"
    REDIS_URL: str = "redis://127.0.0.1:6380/0"
    CORS_ORIGINS: str = "http://localhost:5173"

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()
