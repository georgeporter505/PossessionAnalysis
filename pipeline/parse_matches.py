import json
from pathlib import Path
import pandas as pd

RAW_DIR = Path("../data/raw_matches")

import re

def _slug(title):
    s = title.lower().strip()
    s = re.sub(r"\(.*?\)", "", s)        # drop parentheticals: "xg (xg)" -> "xg"
    s = re.sub(r"[^a-z0-9]+", "_", s)    # non-alnum -> underscore
    return s.strip("_")

def _num(v):
    if v is None:
        return None
    try:
        return float(str(v).rstrip("%").strip())
    except (TypeError, ValueError):
        return None

def extract_match(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    teams = data.get("header", {}).get("teams", [])
    if len(teams) < 2:
        return None
    home, away = teams[0], teams[1]

    row = {
        "match_id": int(path.stem),
        "home_team": home.get("name"),
        "away_team": away.get("name"),
        "home_team_id": home.get("id"),
        "away_team_id": away.get("id"),
        "home_score": home.get("score"),
        "away_score": away.get("score"),
    }

    seen = set()
    for group in data["content"]["stats"]["Periods"]["All"]["stats"]:
        for stat in group.get("stats", []):
            title = (stat.get("title") or "").strip()
            if not title or title in seen:
                continue
            vals = stat.get("stats", [])
            if len(vals) < 2:
                continue
            h, a = _num(vals[0]), _num(vals[1])
            if h is None and a is None:
                continue
            seen.add(title)
            col = _slug(title)
            row[f"home_{col}"] = h
            row[f"away_{col}"] = a
    return row


def main():
    rows = []
    for path in sorted(RAW_DIR.glob("*.json")):
        row = extract_match(path)
        if row:
            rows.append(row)

    df = pd.DataFrame(rows)
    if df.empty:
        print("No rows parsed — check raw JSON keys and STAT_MAP titles.")
        return

    out = Path("../data/pl_2026_27_match_data.csv")
    df.to_csv(out, index=False)
    print(f"Saved {len(df)} matches, {len(df.columns)} columns -> {out}")
    print(df.head(3).to_string())

if __name__ == "__main__":
    main()