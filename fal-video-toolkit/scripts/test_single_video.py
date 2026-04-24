"""
FAL Video Toolkit - Single Video Test
Quick test of avatar video generation with any model.
"""
import os
from pathlib import Path

# ============ CONFIG ============
# Model options:
#   "fal-ai/veo3.1/fast/image-to-video"           # $0.15/sec, 1080p, fast
#   "fal-ai/veo3.1/image-to-video"                # $0.40/sec, 1080p, best quality
#   "fal-ai/bytedance/seedance/v1.5/pro/image-to-video"  # $0.05/sec, good budget
#   "fal-ai/kling-video/v2.5-turbo/pro/image-to-video"   # $0.07/sec, smooth motion

MODEL = "fal-ai/veo3.1/fast/image-to-video"

# Video settings
DURATION = "8s"           # "4s", "6s", or "8s"
RESOLUTION = "1080p"      # "720p" or "1080p"
ASPECT_RATIO = "9:16"     # "9:16" (vertical) or "16:9" (horizontal)
GENERATE_AUDIO = True

# Avatar and script
AVATAR_FILENAME = "avatar.jpg"  # Place in avatars/ folder
SCRIPT = (
    "A professional real estate agent speaks directly to camera in a vibrant "
    "suburban neighborhood with modern homes and tree-lined streets. "
    "Warm smile, confident tone. Shot on Sony A7, shallow depth of field, "
    "golden hour lighting. 4K cinematic quality."
)

# Webhook (optional - for auto-download)
# Get from: lt --port 5000
WEBHOOK_URL = ""  # e.g., "https://my-tunnel.loca.lt/webhook/fal"
# ============ END CONFIG ============

# Load FAL key from .env
def load_env():
    env_path = Path(__file__).parent.parent / ".env"
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            if "=" in line and not line.startswith("#"):
                key, val = line.split("=", 1)
                os.environ.setdefault(key.strip(), val.strip())

load_env()

# Paths
BASE_DIR = Path(__file__).parent.parent
AVATAR_PATH = BASE_DIR / "avatars" / AVATAR_FILENAME
if not AVATAR_PATH.exists():
    print(f"[ERROR] Avatar not found: {AVATAR_PATH}")
    print("Place avatar images in the avatars/ folder")
    exit(1)

# Import after env loaded
from fal_client import upload_file, submit

print(f"Model: {MODEL}")
print(f"Resolution: {RESOLUTION} | Duration: {DURATION} | Aspect: {ASPECT_RATIO}")
print(f"Audio: {GENERATE_AUDIO}")
if WEBHOOK_URL:
    print(f"Webhook: {WEBHOOK_URL}")
else:
    print("Webhook: None (videos won't auto-download)")

print(f"\nUploading avatar: {AVATAR_FILENAME}")
avatar_url = upload_file(str(AVATAR_PATH))
print(f"Avatar URL: {avatar_url[:60]}...")

print("\nSubmitting to FAL...")
result = submit(
    MODEL,
    {
        "prompt": SCRIPT,
        "image_url": avatar_url,
        "aspect_ratio": ASPECT_RATIO,
        "duration": DURATION,
        "resolution": RESOLUTION,
        "generate_audio": GENERATE_AUDIO,
        "auto_fix": True,
    },
    webhook_url=WEBHOOK_URL if WEBHOOK_URL else None,
)

print(f"\nRequest ID: {result.request_id}")
print(f"Status: {result.status()}")

if WEBHOOK_URL:
    print(f"\nVideo will download automatically when complete.")
    print(f"Check videos/completed/ folder in 2-5 minutes.")
else:
    print(f"\n[WARNING] No webhook configured!")
    print(f"Video URL will be temporary. To download manually:")
    print(f"  1. Wait for completion")
    print(f"  2. Check status with: fal_client.status('{MODEL}', '{result.request_id}')")
    print(f"  3. Download from the returned URL")
