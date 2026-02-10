# WhatsApp Flow: Multi-select services (CheckboxGroup)

Use this Flow to let users select **multiple services at once** via checkboxes instead of the add-one-by-one list.

## File

- `mvad_services_flow.json` – One screen with CheckboxGroup (6 services) and Footer "Book Enquiry". On complete, `response_json` includes `selected_services` (array of selected ids).

## Publish in Meta

1. Open [WhatsApp Manager](https://business.facebook.com/wa/manage/) → your WABA → **Account tools** → **Flows**.
2. Create a new Flow (or use the [Flows Playground](https://developers.facebook.com/docs/whatsapp/flows/playground)) and paste/import the contents of `mvad_services_flow.json`.
3. Publish the Flow and note its **Flow name** (or Flow ID).
4. In your app `.env`, set:
   - `WHATSAPP_FLOW_NAME=<your_flow_name>`
   - (Or use Flow ID and set `WHATSAPP_FLOW_ID` if you add that to config.)

## Backend behavior

- If `WHATSAPP_FLOW_NAME` is set, "Multiple services" (and keywords "services" / "options") sends this **Flow message** (user taps CTA → checkbox screen → Book Enquiry).
- If not set, the backend falls back to the **interactive list** (add one service at a time, then Add more / Done).
- When the user completes the Flow, the webhook receives `nfm_reply` with `response_json`; the backend parses `selected_services` and stores the enquiry with `service="multiple"` and `message` = comma-separated ids.

## Prerequisites

- Business verification and message quality required for Flows.
- Flows run on mobile (iOS/Android) only, not on WhatsApp Web.
