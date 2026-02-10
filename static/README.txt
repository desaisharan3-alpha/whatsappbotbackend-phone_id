Place your welcome/logo image here (e.g. logo.png).
Then set WELCOME_IMAGE_URL in .env to your app's public URL + /static/logo.png
Example: WELCOME_IMAGE_URL=https://your-app.run.app/static/logo.png
Image must be HTTPS, PNG or JPG, and the URL must be publicly accessible for WhatsApp to display it.

Checklist:
- Put the logo at static/logo.png (or the path you use in the URL).
- Set WELCOME_IMAGE_URL to the full public HTTPS URL (e.g. https://<your-cloud-run-url>/static/logo.png).
- Build the image after adding static/logo.png (Dockerfile copies static/ into the container), then deploy.
- Restart or redeploy after changing env vars.
- For local testing, use a tunnel (e.g. ngrok) and set WELCOME_IMAGE_URL=https://<ngrok-host>/static/logo.png.
