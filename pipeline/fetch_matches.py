import json
import time
import requests
from pathlib import Path
import os
from fetch_league_stats import league_id

X_MAS_TOKEN = os.environ.get("FOTMOB_X_MAS", "")
if not X_MAS_TOKEN:
    raise RuntimeError("Set FOTMOB_X_MAS environment variable before running")
HEADERS = {"x-mas": X_MAS_TOKEN}
LEAGUE_ID = 47
SEASON_ID = 36781
BASE = f"https://www.fotmob.com/api/data"

RAW_DIR = Path("../data/raw_matches")
RAW_DIR.mkdir(parents=True, exist_ok=True)
CHECKPOINT = Path("../data/fetch_checkpoint.json")

def get_match_ids():
    url = f"{BASE}/leagues?id={LEAGUE_ID}&season={SEASON_ID}"
    data = requests.get(url, headers=HEADERS).json()
    matches = data["fixtures"]["allMatches"]
    return [m["id"] for m in matches if m.get("status", {}).get("finished")]

def load_checkpoint():
    if CHECKPOINT.exists():
        return set(json.loads(CHECKPOINT.read_text()))
    return set()

def save_checkpoint(done):
    CHECKPOINT.write_text(json.dumps(list(done)))

def fetch_match(match_id, session):
    raw_path = RAW_DIR / f"{match_id}.json"
    if raw_path.exists():
        return  # already cached on disk

    url = f"{BASE}/matchDetails?matchId={match_id}"
    for attempt in range(3):
        r = session.get(url, headers=HEADERS, timeout=20)
        if r.status_code == 200:
            raw_path.write_text(r.text, encoding="utf-8")
            return
        if r.status_code == 429:
            wait = 5 * (attempt + 1)
            print(f"  rate-limited, sleeping {wait}s...")
            time.sleep(wait)
            continue
        r.raise_for_status()
    raise RuntimeError(f"Failed to fetch match {match_id} after 3 attempts")

def main():
    match_ids = get_match_ids()
    done = load_checkpoint()
    todo = [mid for mid in match_ids if mid not in done]

    print(f"{len(match_ids)} finished matches, {len(done)} already done, {len(todo)} to fetch")

    session = requests.Session()
    for i, mid in enumerate(todo, 1):
        try:
            fetch_match(mid, session)
            done.add(mid)
            save_checkpoint(done)
            print(f"[{i}/{len(todo)}] ✓ {mid}")
        except Exception as e:
            print(f"[{i}/{len(todo)}] ✗ {mid}: {e}")
        time.sleep(0.4)  # be polite to FotMob

    print(f"\nDone. {len(done)} matches cached in {RAW_DIR}")

if __name__ == "__main__":
    main()