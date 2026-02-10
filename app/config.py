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

    # WhatsApp Flows (optional): flow_name or flow_id for multi-select services flow; if set, "Multiple services" sends Flow instead of list
    whatsapp_flow_name: str = ""

    # Welcome image (optional): HTTPS URL for image shown as header when user says Hi (two-button message). Use WELCOME_IMAGE_URL in .env.
    welcome_image_url: str = ""


settings = Settings()
