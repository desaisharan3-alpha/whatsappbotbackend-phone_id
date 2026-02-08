from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    api_port: int = 8000
    log_level: str = "INFO"

    # WhatsApp Cloud API (required for sending messages)
    whatsapp_token: str = ""
    whatsapp_phone_id: str = ""

    # Webhook verification (required for Meta to verify your endpoint)
    webhook_verify_token: str = ""

    # Database (required for enquiry persistence)
    database_url: str = ""

    # Admin API (optional): if set, GET /admin/enquiries requires X-API-Key header
    admin_api_key: str = ""


settings = Settings()
