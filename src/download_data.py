"""Step 1: download the raw Superstore workbook into data/raw/ (skipped if it is already there)."""
import sys
import urllib.request

from src.config import DATA_URL, MANUAL_DOWNLOAD_HELP, RAW_DIR, RAW_FILE


def download(force: bool = False) -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    if RAW_FILE.exists() and not force:
        print(f"[download] already have {RAW_FILE.name}")
        return
    print(f"[download] fetching dataset from {DATA_URL}")
    try:
        urllib.request.urlretrieve(DATA_URL, RAW_FILE)
    except Exception as exc:  # network blocked, URL moved, etc.
        if RAW_FILE.exists():
            RAW_FILE.unlink()
        sys.exit(f"{MANUAL_DOWNLOAD_HELP}\n(error: {exc})")
    print(f"[download] saved {RAW_FILE} ({RAW_FILE.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    download(force="--force" in sys.argv)
