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

    # Welcome image: shown when user says Hi. Set WELCOME_IMAGE_URL to full HTTPS URL, or set APP_PUBLIC_URL to use static file.
    welcome_image_url: str = ""
    # If welcome_image_url is not set, URL is built from APP_PUBLIC_URL + /static/ + welcome_image_path (file in static/ folder).
    app_public_url: str = ""
    welcome_image_path: str = "mvad.png"


settings = Settings()
