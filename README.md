# JARVIS AI — Windows laptop + Android phone

This version is designed for a **Windows laptop running the JARVIS server** and an **Android phone connecting over the same trusted Wi-Fi**. The laptop runs the approved local commands; the phone is the remote screen, microphone and speaker.

## Important architecture note

Do not deploy this version to Render or another cloud host if you expect it to open apps on your personal laptop. A cloud host can only control its own remote machine. For laptop control, run `app.py` on your Windows laptop and connect the phone to that laptop's local network address.

## Features

- English and Hindi text chat.
- Online AI through Google Gemini’s OpenAI-compatible Chat Completions endpoint (Gemini is the default provider).
- Small offline fallback for greetings, date/time and safe local commands.
- English/Hindi microphone language selection (browser support varies).
- Browser text-to-speech.
- Access-token pairing.
- Fixed allowlist of laptop actions: Calculator, Notepad, Paint and browser on Windows.
- API key remains in the laptop's `.env` file and is never sent to the browser.

## 1. Install on Windows 10/11

1. Install Python 3.11 or newer from https://www.python.org/downloads/windows/ . During setup, enable **Add Python to PATH**.
2. Extract the `JARVIS_AI_Fixed.zip` file.
3. Open the extracted `JARVIS_AI_Fixed` folder.
4. Copy `.env.example` and rename the copy to `.env`.
5. Open `.env` in Notepad. Replace `JARVIS_ACCESS_TOKEN` with a long private random token. Add your provider API key after `JARVIS_API_KEY=`.
6. Save `.env`. Do not upload `.env` to GitHub or send it to anyone.
7. Double-click `start_windows.bat`. Wait until the terminal says the server is running.
8. On the laptop, open http://127.0.0.1:8000 .

Example `.env` (use your own secret values):
```env
JARVIS_ACCESS_TOKEN=your-own-long-private-token
JARVIS_API_KEY=your-provider-api-key
JARVIS_MODEL=gemini-3.8-flash
JARVIS_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
```

For Google Gemini, create an API key in Google AI Studio and put it only in JARVIS_API_KEY. This project uses the Gemini OpenAI-compatible endpoint and defaults to model gemini-3.8-flash. Check your Google AI Studio project’s model availability, quota and billing status. Never paste your API key into the chat, browser page, GitHub, or a screenshot.

## 2. Deploy the online JARVIS website on Render (Gemini)

1. Push the project folder contents to your GitHub repository (do not include a real `.env` file).
2. In Render, create a **Web Service** connected to that repository.
3. Set **Root Directory** to blank (or `.`), because `app.py` and `requirements.txt` are in the repository root. Do not set it to `backend`.
4. Set **Build Command** to `pip install -r requirements.txt`.
5. Set **Start Command** to `uvicorn app:app --host 0.0.0.0 --port $PORT`.
6. In Render → Environment, add `JARVIS_ACCESS_TOKEN` (a long private token), `JARVIS_API_KEY` (your Gemini API key), `JARVIS_MODEL` (`gemini-3.8-flash`), and `JARVIS_BASE_URL` (`https://generativelanguage.googleapis.com/v1beta/openai`).
7. Save and deploy. Open the deployed website and pair it using your `JARVIS_ACCESS_TOKEN`. Choose **Online AI** or **Auto** mode to test Gemini.

A Render-hosted service can answer online AI questions, but laptop commands execute on the Render server, not on your personal Windows laptop. To control apps on your own laptop, run the server locally on Windows and connect your phone over the same trusted Wi-Fi as described below.

## 3. Connect Android phone

1. Connect the Android phone and Windows laptop to the same trusted Wi-Fi.
2. On Windows, open Command Prompt and run `ipconfig`.
3. Find the IPv4 address under the active Wi-Fi adapter (for example `192.168.1.25`).
4. In Android Chrome, open `http://192.168.1.25:8000`, replacing the example with your laptop's actual IPv4 address.
5. Enter the same `JARVIS_ACCESS_TOKEN` value from `.env` and tap **Pair device**, then **Check status**.
6. Use Chrome's menu → **Add to Home screen** to create an app-like shortcut.

If Windows Firewall asks, allow Python on **Private networks only**. Do not use public Wi-Fi, router port forwarding, or expose port 8000 to the public internet. Use a trusted home network.

## 4. Online and offline modes

- **Auto**: tries online AI first. If the provider is unavailable, it shows an offline fallback and the error.
- **Online AI**: requires a valid API key, supported model, internet and provider API access.
- **Offline tools**: only basic built-in replies and approved local commands. It is not a full offline language model.

After editing `.env`, stop the server with Ctrl+C and run `start_windows.bat` again.

## 5. Supported local commands

On the Windows laptop, try:
- `open calculator`
- `open notepad`
- `open paint`
- `open browser`
- `समय बताओ`

This project deliberately does not run arbitrary terminal commands, scripts, shutdown, file deletion or unrestricted system actions.

## 6. Troubleshooting

- **JARVIS is not secured yet**: confirm `.env` exists beside `app.py` and set a private `JARVIS_ACCESS_TOKEN`.
- **Online AI key not configured**: set `JARVIS_API_KEY` in `.env`, save, stop the server with Ctrl+C, and restart it.
- **HTTP 401 / Device not paired**: enter the exact `JARVIS_ACCESS_TOKEN` and tap Pair device.
- **HTTP 502 / AI provider error**: check API key, API billing/credits, model name and provider base URL.
- **Phone cannot open the page**: confirm both devices are on the same Wi-Fi, use the laptop's current IPv4 address, keep the server running, and allow Python on Private networks in Windows Firewall.
- **Voice input unavailable**: try current Chrome and allow microphone permission. Speech recognition varies by browser/device; text input remains available.

## Security

- Treat the access token and API key like passwords.
- The server listens on the laptop's network interface so your phone can reach it. Only use a trusted private Wi-Fi network.
- Anyone with the token and network access can use this assistant and its allowlisted actions.
- Keep the laptop firewall enabled. Do not port-forward this service to the internet.
- Browser speech recognition may send audio to the browser provider for transcription. Use text input if you do not want that.
