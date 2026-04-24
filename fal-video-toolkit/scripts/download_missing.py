"""
FAL Video Toolkit - Download Missing Videos
Re-download any videos that weren't auto-downloaded by webhook.
"""
import os, json, urllib.request
from pathlib import Path

def load_env():
    env_path = Path(__file__).parent.parent / ".env"
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            if "=" in line and not line.startswith("#"):
                key, val = line.split("=", 1)
                os.environ.setdefault(key.strip(), val.strip())

load_env()

BASE_DIR = Path(__file__).parent.parent
DOWNLOAD_DIR = BASE_DIR / "videos" / "completed"
RESULTS_DIR = BASE_DIR / "results"

DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def download_file(url, dest_path, timeout=120):
    """Download a file from URL."""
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
        print(f"  Failed: {e}")
        return False


def main():
    downloaded = 0
    skipped = 0
    failed = 0
    
    print(f"Checking for missing videos...")
    print(f"Results dir: {RESULTS_DIR}")
    print(f"Download dir: {DOWNLOAD_DIR}\n")
    
    if not RESULTS_DIR.exists():
        print("No results folder found. Nothing to download.")
        return
    
    for fname in os.listdir(RESULTS_DIR):
        if not fname.endswith('.json'):
            continue
        
        fpath = RESULTS_DIR / fname
        try:
            with open(fpath) as f:
                data = json.load(f)
        except (json.JSONDecodeError, IOError):
            continue
        
        request_id = data.get('request_id', 'unknown')
        status = data.get('status', 'unknown')
        
        if status != 'OK':
            continue
        
        # Extract video URL
        video_url = None
        payload = data.get('payload', {})
        if isinstance(payload, dict):
            video = payload.get('video', {})
            if isinstance(video, dict):
                video_url = video.get('url')
        
        if not video_url:
            continue
        
        # Check if already downloaded
        ext = os.path.splitext(video_url.split('/')[-1])[-1] or '.mp4'
        filename = f"{request_id[:8]}{ext}"
        dest = DOWNLOAD_DIR / filename
        
        if dest.exists():
            skipped += 1
            continue
        
        # Download
        print(f"[DL] {request_id[:16]}... -> {filename}")
        ok = download_file(video_url, str(dest))
        if ok:
            size_mb = os.path.getsize(dest) / (1024 * 1024)
            print(f"     OK {size_mb:.1f} MB")
            downloaded += 1
        else:
            failed += 1
    
    print(f"\n{'='*50}")
    print(f"Done: {downloaded} downloaded, {skipped} already had, {failed} failed")
    print(f"Videos saved to: {DOWNLOAD_DIR}")


if __name__ == "__main__":
    main()
