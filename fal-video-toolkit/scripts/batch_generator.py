"""
FAL Video Toolkit - Batch Generator
Generate videos for multiple neighborhoods with auto-assigned avatars.
"""
import os, json, time, random
from pathlib import Path
from datetime import datetime

# ============ CONFIG ============
MODEL = "fal-ai/bytedance/seedance/v1.5/pro/image-to-video"  # Best budget option
DURATION = 5                    # Seedance: 4-12 seconds
RESOLUTION = "720p"              # 720p or 1080p
ASPECT_RATIO = "9:16"
GENERATE_AUDIO = True

# Rate limiting
MAX_CONCURRENT = 3
DELAY_SECONDS = 2

# Neighborhoods to generate
NEIGHBORHOODS = [
    "Frisco", "Plano", "McKinney", "Allen", "Prosper",
    "Dallas", "Fort Worth", "Arlington", "Irving", "Garland",
    "Houston", "Sugar Land", "Katy", "The Woodlands", "Pearland",
    "Austin", "Round Rock", "Cedar Park", "Georgetown", "Pflugerville",
    "San Antonio", "New Braunfels", "Schertz", "Cibolo", "Converse",
    "El Paso", "Lubbock", "Amarillo", "Waco", "Corpus Christi",
    "Laredo", "Brownsville", "Tyler", "Beaumont", "Midland",
    "Odessa", "Abilene", "Denton", "Carrollton", "Richardson"
]

# Script template (customize per neighborhood)
def get_script(neighborhood):
    return (
        f"A professional real estate agent welcomes you to {neighborhood}. "
        f"Standing in a beautiful suburban neighborhood with modern homes, "
        f"tree-lined streets, and well-manicured lawns. Warm smile, confident "
        f"body language, professional attire. Shot on Sony A7, shallow depth "
        f"of field, golden hour lighting. Cinematic quality."
    )

# Webhook URL (optional)
WEBHOOK_URL = ""
# ============ END CONFIG ============

# Load env
def load_env():
    env_path = Path(__file__).parent.parent / ".env"
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            if "=" in line and not line.startswith("#"):
                key, val = line.split("=", 1)
                os.environ.setdefault(key.strip(), val.strip())

load_env()

BASE_DIR = Path(__file__).parent.parent
AVATAR_DIR = BASE_DIR / "avatars"
STATE_FILE = BASE_DIR / "queue_state.json"

# Find avatars
avatar_files = list(AVATAR_DIR.glob("*.jpg")) + list(AVATAR_DIR.glob("*.png"))
if not avatar_files:
    print("[ERROR] No avatars found in avatars/ folder")
    print("Add JPG/PNG images to avatars/ folder and retry")
    exit(1)

print(f"Found {len(avatar_files)} avatars")
print(f"Processing {len(NEIGHBORHOODS)} neighborhoods")
print(f"Model: {MODEL}")
print(f"Resolution: {RESOLUTION} | Duration: {DURATION}s")
print()

# Assign avatars to neighborhoods
assignments = {}
avatar_idx = 0
for neighborhood in NEIGHBORHOODS:
    assignments[neighborhood] = avatar_files[avatar_idx % len(avatar_files)]
    avatar_idx += 1

# Load state
if STATE_FILE.exists():
    state = json.loads(STATE_FILE.read_text())
    completed = set(state.get("completed", []))
    submitted = {k: v for k, v in state.get("submitted", {}).items() if v != "completed"}
else:
    state = {"completed": [], "submitted": {}, "failed": []}
    completed = set()
    submitted = {}

from fal_client import upload_file, submit

# Track new submissions
new_submissions = 0

for neighborhood in NEIGHBORHOODS:
    # Skip if already done
    if neighborhood in completed:
        print(f"[SKIP] {neighborhood} — already completed")
        continue
    
    # Skip if already submitted and pending
    if neighborhood in submitted:
        print(f"[PENDING] {neighborhood} — request {submitted[neighborhood][:16]}...")
        continue
    
    # Submit new job
    avatar_path = assignments[neighborhood]
    print(f"[SUBMIT] {neighborhood} using {avatar_path.name}")
    
    try:
        # Upload avatar
        avatar_url = upload_file(str(avatar_path))
        
        # Build prompt
        script = get_script(neighborhood)
        
        # Submit to FAL
        result = submit(
            MODEL,
            {
                "prompt": script,
                "image_url": avatar_url,
                "aspect_ratio": ASPECT_RATIO,
                "duration": DURATION,
                "resolution": RESOLUTION,
                "generate_audio": GENERATE_AUDIO,
            },
            webhook_url=WEBHOOK_URL if WEBHOOK_URL else None,
        )
        
        # Track submission
        submitted[neighborhood] = result.request_id
        new_submissions += 1
        
        print(f"  -> Request ID: {result.request_id}")
        
        # Rate limit
        if new_submissions % MAX_CONCURRENT == 0:
            print(f"\nPausing {DELAY_SECONDS}s for rate limit...\n")
            time.sleep(DELAY_SECONDS)
        else:
            time.sleep(0.5)
            
    except Exception as e:
        print(f"  [ERROR] {e}")
        state.setdefault("failed", []).append({"neighborhood": neighborhood, "error": str(e)})

# Save state
state["submitted"] = submitted
state["completed"] = list(completed)
STATE_FILE.write_text(json.dumps(state, indent=2))

print(f"\n{'='*50}")
print(f"Batch complete!")
print(f"New submissions: {new_submissions}")
print(f"Pending: {len(submitted) - len(completed)}")
print(f"Completed: {len(completed)}")
print(f"\nState saved to: {STATE_FILE}")
print(f"Run again later to check status and submit remaining jobs.")
