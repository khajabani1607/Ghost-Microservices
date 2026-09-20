from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://ghost:ghost@postgres:5432/ghost"

    redis_host: str = "redis"
    redis_port: int = 6379
    redis_db: int = 0

    kafka_bootstrap_servers: str = "kafka:9092"
    kafka_topic_incidents: str = "incidents"

    class Config:
        env_file = ".env"
        extra = "ignore"

    @property
    def redis_url(self) -> str:
        return f"redis://{self.redis_host}:{self.redis_port}/{self.redis_db}"

    @property
    def expired_channel(self) -> str:
        return f"__keyevent@{self.redis_db}__:expired"


settings = Settings()
