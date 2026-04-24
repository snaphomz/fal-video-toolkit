# FAL Video Toolkit

AI-powered avatar video generation using FAL's Veo 3.1 and Seedance models. Generate talking head videos from avatar images with neighborhood-specific scripts.

## Features

- **Single video test** — Quick test any model with custom prompt
- **Batch generation** — Generate 40+ neighborhood videos automatically
- **Webhook auto-download** — FAL callbacks auto-save videos locally
- **Slack notifications** — Get alerts when videos complete
- **State persistence** — Resume interrupted batches

## Quick Start

### 1. Install

```bash
git clone <repo-url>
cd fal-video-toolkit
pip install -r requirements.txt
```

### 2. Configure

Copy `.env.example` to `.env` and add your keys:

```bash
# Required
FAL_KEY=your_fal_key_here

# Optional (for Slack notifications)
SLACK_BOT_TOKEN=xoxb-your-token
SLACK_CHANNEL_ID=C0ASRNQ3JBC
```

Get your FAL key at: https://fal.ai/dashboard/keys

### 3. Add Avatars

Place avatar images in `avatars/` folder:
- Supported: JPG, PNG
- Recommended: 512x512 or 1024x1024
- Named: `avatar1.jpg`, `agent.png`, etc.

### 4. Test Single Video

```bash
python scripts/test_single_video.py
```

This runs a quick 5-8 second test with Veo 3.1 Fast at 1080p.

### 5. Start Webhook Server (Optional)

For auto-download and Slack notifications:

```bash
# Terminal 1: Start webhook receiver
python scripts/webhook_server.py

# Terminal 2: Start tunnel (install with: npm install -g localtunnel)
lt --port 5000 --subdomain my-fal-webhook

# Update .env with webhook URL:
# WEBHOOK_URL=https://my-fal-webhook.loca.lt/webhook/fal
```

### 6. Run Batch Generation

```bash
python scripts/batch_generator.py
```

Generates videos for all 40 neighborhoods with auto-assigned avatars.

## Project Structure

```
fal-video-toolkit/
├── avatars/              # Avatar images (JPG/PNG)
├── videos/
│   └── completed/        # Downloaded videos (auto-created)
├── scripts/
│   ├── test_single_video.py      # Quick test script
│   ├── batch_generator.py        # 40-neighborhood batch
│   ├── webhook_server.py         # FAL webhook receiver
│   └── download_missing.py       # Re-download if webhook missed
├── .env.example          # Config template
├── requirements.txt      # Python deps
└── README.md            # This file
```

## Configuration

### Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `FAL_KEY` | Yes | FAL API key from dashboard |
| `SLACK_BOT_TOKEN` | No | Slack bot token for notifications |
| `SLACK_CHANNEL_ID` | No | Slack channel ID (e.g., C0ASRNQ3JBC) |
| `WEBHOOK_PORT` | No | Port for webhook server (default: 5000) |

### Available Models

| Model | Cost | Quality | Best For |
|-------|------|---------|----------|
| `fal-ai/veo3.1/fast/image-to-video` | $0.15/sec | Good | Fast iteration |
| `fal-ai/veo3.1/image-to-video` | $0.40/sec | Better | Production quality |
| `fal-ai/bytedance/seedance/v1.5/pro/image-to-video` | $0.05/sec | Good | Budget-friendly |
| `fal-ai/kling-video/v2.5-turbo/pro/image-to-video` | $0.07/sec | Great motion | Fluid movement |

## Usage

### Single Video Test

Edit `scripts/test_single_video.py`:

```python
MODEL = "fal-ai/veo3.1/fast/image-to-video"  # Change model here
SCRIPT = "Your custom prompt here..."
DURATION = "8s"  # 4s, 6s, or 8s
RESOLUTION = "1080p"  # 720p or 1080p
```

Run:
```bash
python scripts/test_single_video.py
```

### Batch Generation

Edit `scripts/batch_generator.py`:

```python
NEIGHBORHOODS = [
    "Frisco",
    "Plano",
    # ... add more
]

MODEL = "fal-ai/veo3.1/fast/image-to-video"
DURATION = "8s"
RESOLUTION = "1080p"
```

Run:
```bash
python scripts/batch_generator.py
```

State is saved to `memory/queue_state.json` — you can resume if interrupted.

### Webhook Server

The webhook server auto-downloads completed videos and posts Slack notifications.

**Without webhook:** Videos stay on FAL's temporary URLs (expire after 24h). Download manually.

**With webhook:** Videos auto-download to `videos/completed/` + Slack alert.

Start webhook:
```bash
python scripts/webhook_server.py
```

Default port: 5000

### Download Missing Videos

If webhook missed any videos:

```bash
python scripts/download_missing.py
```

Reads all JSON results from `memory/fal_results/` and downloads any missing videos.

## Model Comparison

Tested configurations for avatar videos:

### Best Face Quality
- **Veo 3.1 (Standard)** — $0.40/sec, best face fidelity
- **Seedance 1.5 Pro** — $0.05/sec, good face quality, budget option

### Best Motion
- **Kling 2.5 Turbo Pro** — $0.07/sec, smoothest motion
- **Veo 3.1 Fast** — $0.15/sec, balanced quality/speed

### Best Budget
- **Seedance 1.5 Pro** — ~$0.26 per 5s video at 720p

## Troubleshooting

### "No module named fal_client"
```bash
pip install fal-client flask
```

### "FAL_KEY not set"
Create `.env` file with your FAL key.

### Videos not downloading
Check webhook server is running:
```bash
curl http://localhost:5000/health
```

Should return: `{"status": "ok"}`

### Tunnel not working
Install localtunnel:
```bash
npm install -g localtunnel
lt --port 5000
```

Or use ngrok:
```bash
ngrok http 5000
```

## Costs

Approximate costs per 8-second video:

| Model | 720p | 1080p |
|-------|------|-------|
| Veo 3.1 Fast | $1.20 | $1.20 |
| Veo 3.1 Std | — | $3.20 |
| Seedance 1.5 | $0.26 | $0.52 |
| Kling 2.5 | $0.56 | — |

Batch of 40 videos (Seedance 720p): **~$10**

## License

Private — Snaphomz internal use

## Support

- FAL docs: https://fal.ai/docs
- Model pricing: https://fal.ai/pricing
