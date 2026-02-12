Place your welcome/logo image here. The code uses static/mvad.png by default (see WELCOME_IMAGE_PATH in config).
Image must be HTTPS, PNG or JPG, and the URL must be publicly accessible for WhatsApp to display it.

Option A - Use the static file (recommended if you put the image here):
- Put your image in static/ (default filename: mvad.png).
- Set APP_PUBLIC_URL in .env to your app's public URL (e.g. https://your-app.run.app or https://<ngrok-host>).
- The app will use APP_PUBLIC_URL/static/mvad.png (or WELCOME_IMAGE_PATH if you set it).

Option B - Full URL:
- Set WELCOME_IMAGE_URL to the full HTTPS URL (e.g. https://your-app.run.app/static/mvad.png).

Checklist:
- Add image to static/ (e.g. mvad.png). Dockerfile copies static/ into the container.
- Set either APP_PUBLIC_URL or WELCOME_IMAGE_URL. For local testing, use ngrok and set APP_PUBLIC_URL=https://<ngrok-host>.
- Restart or redeploy after changing env vars.
