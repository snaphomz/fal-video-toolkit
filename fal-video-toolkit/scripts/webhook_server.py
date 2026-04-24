"""
FAL Video Toolkit - Webhook Server
Auto-downloads completed videos and posts Slack notifications.
"""
import os, json, urllib.request, re
from pathlib import Path
from flask import Flask, request, jsonify

app = Flask(__name__)

# Load config
def load_env():
    env_path = Path(__file__).parent.parent / ".env"
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            if "=" in line and not line.startswith("#"):
                key, val = line.split("=", 1)
                os.environ.setdefault(key.strip(), val.strip())

load_env()

SLACK_CHANNEL_ID = os.environ.get("SLACK_CHANNEL_ID", "C0ASRNQ3JBC")
DOWNLOAD_DIR = Path(__file__).parent.parent / "videos" / "completed"
RESULTS_DIR = Path(__file__).parent.parent / "results"
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def _get_slack_token():
    """Extract bot token from env or config."""
    token = os.environ.get("SLACK_BOT_TOKEN")
    if token:
        return token
    try:
        raw = open(os.path.expanduser("~/.openclaw/openclaw.json")).read()
        m = re.search(r'"botToken":\s*"([^"]+)"', raw)
        return m.group(1) if m else None
    except Exception:
        return None


def post_slack(text):
    """Post to Slack using bot token."""
    bot_token = _get_slack_token()
    if not bot_token:
        print("[SLACK] No bot token configured")
        return
    
    payload = json.dumps({
        "channel": SLACK_CHANNEL_ID,
        "text": text,
        "unfurl_links": False,
    }).encode()
    
    req = urllib.request.Request(
        "https://slack.com/api/chat.postMessage",
        data=payload,
        headers={"Authorization": f"Bearer {bot_token}", "Content-Type": "application/json"},
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            result = json.loads(resp.read())
            if result.get("ok"):
                print(f"[SLACK] Posted to {SLACK_CHANNEL_ID}")
            else:
                print(f"[SLACK] Error: {result.get('error')}")
    except Exception as e:
        print(f"[SLACK] Post failed: {e}")


def download_file(url, dest_path, timeout=120):
    """Download a file from URL to dest_path."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            with open(dest_path, "wb") as out:
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    out.write(chunk)
        return True
    except Exception as e:
        print(f"[DOWNLOAD] Failed: {e}")
        return False


@app.route("/webhook/fal", methods=["POST"])
def fal_webhook():
    """Receive FAL completion webhook."""
    try:
        data = request.get_json(force=True)
    except Exception:
        data = request.form.to_dict()
    
    request_id = data.get("request_id", "unknown")
    status = data.get("status", "unknown")
    
    # Save raw payload
    out_file = RESULTS_DIR / f"{request_id}.json"
    with open(out_file, "w") as f:
        json.dump(data, f, indent=2, default=str)
    
    print(f"[WEBHOOK] {request_id} -> {status}")
    
    if status == "OK":
        # Extract video URL
        video_url = None
        payload = data.get("payload", {})
        if isinstance(payload, dict):
            video = payload.get("video", {})
            if isinstance(video, dict):
                video_url = video.get("url")
        
        if video_url:
            ext = os.path.splitext(video_url.split("/")[-1])[-1] or ".mp4"
            filename = f"{request_id[:8]}{ext}"
            dest = DOWNLOAD_DIR / filename
            
            print(f"[DOWNLOAD] {video_url[:60]}...")
            ok = download_file(video_url, str(dest))
            
            if ok:
                size_mb = os.path.getsize(dest) / (1024 * 1024)
                msg = (
                    f"clapper: *Video Ready!*\n"
                    f"> *Request ID:* `{request_id}`\n"
                    f"> *Size:* {size_mb:.1f} MB\n"
                    f"> *File:* `{filename}`"
                )
                post_slack(msg)
                print(f"[COMPLETED] {size_mb:.1f} MB -> {dest.name}")
            else:
                post_slack(f"warning: *Download Failed*\n> *Request:* `{request_id}`")
                print(f"[FAILED DL] {request_id}")
    
    elif status == "ERROR":
        error = data.get("error", "unknown")
        post_slack(f"x: *Video Failed*\n> *Request:* `{request_id}`\n> *Error:* {error}")
        print(f"[FAILED] {request_id}: {error}")
    
    return jsonify({"status": "received"})


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "fal-webhook-receiver"})


if __name__ == "__main__":
    port = int(os.environ.get("WEBHOOK_PORT", 5000))
    print(f"Starting FAL webhook receiver on port {port}...")
    print(f"Download dir: {DOWNLOAD_DIR}")
    print(f"Results dir: {RESULTS_DIR}")
    print(f"\nHealth check: http://localhost:{port}/health")
    print(f"Webhook endpoint: http://localhost:{port}/webhook/fal")
    print(f"\nTo expose publicly, run in another terminal:")
    print(f"  npx localtunnel --port {port}")
    print()
    app.run(host="0.0.0.0", port=port, debug=False, threaded=True)
