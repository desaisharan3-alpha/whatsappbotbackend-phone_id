# WhatsApp Automation Backend

FastAPI backend for WhatsApp Cloud API: conversational flow (intro + service buttons, Book Enquiry), enquiry storage in PostgreSQL, and admin API to list enquiries.

## Run with Docker

**Build the image:**

```bash
docker build -t whatapp-bot-backend .
```

**Run the container:**

```bash
docker run -p 8000:8000 --env-file .env whatapp-bot-backend
```

Or pass env vars explicitly:

```bash
docker run -p 8000:8000 \
  -e DATABASE_URL="postgresql://user:pass@host:5432/dbname" \
  -e WHATSAPP_TOKEN="your_token" \
  -e WHATSAPP_PHONE_ID="your_phone_id" \
  -e WEBHOOK_VERIFY_TOKEN="your_verify_token" \
  whatapp-bot-backend
```

Then open `http://localhost:8000/health` and `http://localhost:8000/docs`. Webhook: `POST http://localhost:8000/webhook/whatsapp`.

## Run locally (without Docker)

```bash
python -m venv .venv
.venv\Scripts\activate   # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Env variables

| Variable | Required | Description |
|----------|----------|-------------|
| `DATABASE_URL` | For DB | PostgreSQL URL (e.g. `postgresql://user:pass@host:5432/dbname`). If password has `@`, use `%40`. |
| `WHATSAPP_TOKEN` | For sending | Meta WhatsApp Cloud API token. |
| `WHATSAPP_PHONE_ID` | For sending | Business phone number ID from Meta. |
| `WEBHOOK_VERIFY_TOKEN` | For webhook | String you set in Meta app; must match when Meta verifies the webhook. |
| `ADMIN_API_KEY` | Optional | If set, `GET /admin/enquiries` requires header `X-API-Key: <value>`. |
| `API_PORT` | Optional | Default `8000`. |
| `LOG_LEVEL` | Optional | Default `INFO`. |

Create a `.env` file in the project root with these variables (do not commit `.env`).
