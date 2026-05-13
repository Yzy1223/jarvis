"""
全局配置，从 .env 文件读取
"""
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # OpenAI / Proxy
    openai_api_key: str = Field(..., env="OPENAI_API_KEY")
    openai_base_url: str = Field("https://api.openai.com/v1", env="OPENAI_BASE_URL")
    openai_model: str = Field("gpt-4o", env="OPENAI_MODEL")

    # Vector Store
    chroma_persist_dir: str = Field("./data/chroma", env="CHROMA_PERSIST_DIR")

    # Redis
    redis_url: str = Field("redis://localhost:6379/0", env="REDIS_URL")

    # Logging
    log_level: str = Field("INFO", env="LOG_LEVEL")

    # Skill Forge 阈值：经验被使用几次后提炼为 Skill
    skill_forge_threshold: int = 3

    # Inspector 最大重试次数
    inspector_max_retries: int = 3

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
