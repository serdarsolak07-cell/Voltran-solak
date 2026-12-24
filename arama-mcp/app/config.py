from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-v4-flash"

    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_timeout_seconds: int = 120

    github_token: str = ""
    hf_token: str = ""

    max_auto_download_bytes: int = 52_428_800
    download_dir: Path = ROOT / "downloads"
    data_dir: Path = ROOT / "data"

    host: str = "127.0.0.1"
    port: int = 1111
    log_level: str = "INFO"
    vram_gb: float = 16.0
    vram_vision_min_gb: float = 12.0
    vision_model: str = ""
    training_dir: Path = ROOT / "trainings"


settings = Settings()
settings.download_dir.mkdir(parents=True, exist_ok=True)
settings.data_dir.mkdir(parents=True, exist_ok=True)
settings.training_dir.mkdir(parents=True, exist_ok=True)
