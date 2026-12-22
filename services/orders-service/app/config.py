from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    mongo_url: str = "mongodb://ghost:ghost@mongo:27017/?authSource=admin"
    mongo_db: str = "orders"
    service_name: str = "orders-service"
    depends_on: str = "payment-service,inventory-service"
    ghost_api_url: str = "http://ghost-api:8000"

    rabbitmq_user: str = "ghost"
    rabbitmq_password: str = "ghost"
    rabbitmq_host: str = "rabbitmq"
    rabbitmq_port: int = 5672
    rabbitmq_exchange: str = "domain_events"

    heartbeat_interval_seconds: int = 5

    class Config:
        env_file = ".env"
        extra = "ignore"

    @property
    def rabbitmq_url(self) -> str:
        return f"amqp://{self.rabbitmq_user}:{self.rabbitmq_password}@{self.rabbitmq_host}:{self.rabbitmq_port}/"

    @property
    def depends_on_list(self) -> list[str]:
        return [d.strip() for d in self.depends_on.split(",") if d.strip()]


settings = Settings()
