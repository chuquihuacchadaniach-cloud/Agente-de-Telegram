from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    telegram_bot_token: str
    telegram_webhook_secret: str

    groq_api_key: str
    groq_model: str = "llama-3.3-70b-versatile"

    google_credentials_json: str = ""
    google_credentials_json_path: str = ""
    google_sheet_id: str

    public_base_url: str = ""


settings = Settings()
