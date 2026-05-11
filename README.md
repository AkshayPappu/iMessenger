# iMessenger — AI-Powered iMessage Auto-Reply

Receives iMessages via BlueBubbles, uses Google Gemini to score relevance and
auto-reply, and shows everything on a live dashboard.

## Prerequisites

- Python 3.11+
- A Mac running [BlueBubbles Server](https://bluebubbles.app/) (or a macOS VM)
- A [Google Gemini API key](https://aistudio.google.com/apikey) (free tier)

## Quick Start

```bash
# 1. Clone & enter the project
git clone https://github.com/AkshayPappu/iMessenger.git
cd iMessenger

# 2. Create a virtual environment
python -m venv .venv
.venv\Scripts\activate   # Windows
# source .venv/bin/activate  # macOS/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set up environment variables
copy .env.example .env   # then open .env and fill in your keys

# 5. Run the app
python app.py
```

The dashboard is at **http://localhost:5000**.

## Setting Up BlueBubbles

1. Install [BlueBubbles Server](https://bluebubbles.app/) on your Mac.
2. Sign into iMessage on the Mac.
3. In BlueBubbles Server, go to **API & Webhooks**.
4. Note the server URL (default `http://localhost:1234`) and your server password.
5. Click **Add Webhook** and enter your iMessenger app's URL:
   ```
   http://<your-ip>:5000/webhook
   ```
   If the app runs on the same Mac, use `http://localhost:5000/webhook`.
6. Under **Event Subscriptions**, select `new-message`.
7. Save the webhook.

### Using ngrok (if app and Mac are on different networks)

1. Run ngrok on the machine running this app:
   ```bash
   ngrok http 5000
   ```
2. Use the ngrok URL as the webhook in BlueBubbles:
   ```
   https://xxxx.ngrok-free.app/webhook
   ```

## How It Works

1. Someone sends you an iMessage.
2. BlueBubbles Server receives it and POSTs to `/webhook`.
3. The AI agent (Gemini 2.5 Flash) scores the message's relevance (0-10)
   based on your profile context.
4. If the score meets your threshold, Gemini drafts a reply and BlueBubbles
   sends it as an iMessage.
5. The dashboard updates in real-time via Server-Sent Events.

## Configuration

All settings live in `.env`. You can also change the relevance threshold and
your profile context live from the dashboard's Settings panel.

| Variable | Description |
|---|---|
| `BB_SERVER_URL` | BlueBubbles server address (e.g. `http://localhost:1234`) |
| `BB_PASSWORD` | BlueBubbles server password |
| `GEMINI_API_KEY` | From Google AI Studio |
| `RELEVANCE_THRESHOLD` | 0-10, default `5` |
| `USER_CONTEXT` | Describe yourself for the AI |

## Cost

| Service | Cost |
|---|---|
| BlueBubbles | Free and open-source |
| Google Gemini API | Free tier |
| Hosting (local) | Free |
