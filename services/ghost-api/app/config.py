from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://ghost:ghost@postgres:5432/ghost"

    redis_host: str = "redis"
    redis_port: int = 6379

    kafka_bootstrap_servers: str = "kafka:9092"
    kafka_topic_heartbeats: str = "heartbeats"
    kafka_topic_latency_alerts: str = "latency-alerts"
    kafka_topic_incidents: str = "incidents"

    rabbitmq_user: str = "ghost"
    rabbitmq_password: str = "ghost"
    rabbitmq_host: str = "rabbitmq"
    rabbitmq_port: int = 5672
    rabbitmq_exchange: str = "domain_events"

    heartbeat_interval_seconds: int = 5
    heartbeat_ttl_multiplier: int = 3

    chaos_targets: str = "orders-service,payment-service,inventory-service"
    chaos_recovery_seconds: int = 20
    docker_socket: str = "/var/run/docker.sock"

    class Config:
        env_file = ".env"
        extra = "ignore"

    @property
    def rabbitmq_url(self) -> str:
        return f"amqp://{self.rabbitmq_user}:{self.rabbitmq_password}@{self.rabbitmq_host}:{self.rabbitmq_port}/"

    @property
    def redis_url(self) -> str:
        return f"redis://{self.redis_host}:{self.redis_port}/0"

    @property
    def chaos_target_list(self) -> list[str]:
        return [t.strip() for t in self.chaos_targets.split(",") if t.strip()]

    @property
    def heartbeat_ttl_seconds(self) -> int:
        return self.heartbeat_interval_seconds * self.heartbeat_ttl_multiplier


settings = Settings()
