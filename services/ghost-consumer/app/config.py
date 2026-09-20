from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    kafka_bootstrap_servers: str = "kafka:9092"
    kafka_topic_heartbeats: str = "heartbeats"
    kafka_topic_latency_alerts: str = "latency-alerts"

    latency_p95_threshold_ms: float = 400.0
    latency_window_size: int = 50

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
