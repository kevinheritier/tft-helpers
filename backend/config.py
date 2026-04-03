from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    riot_api_key: str = ""
    database_url: str = "postgresql+asyncpg://tft:tft_password@localhost:5432/tft_helpers"

    crawl_region: str = "europe"
    crawl_platform: str = "euw1"
    crawl_interval_hours: int = 3

    # Minimum rank to crawl
    min_tier: str = "DIAMOND"

    model_config = {"env_file": "../.env"}


settings = Settings()
