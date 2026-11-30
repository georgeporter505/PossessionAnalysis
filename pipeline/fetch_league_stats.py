import requests
import pandas as pd
from pathlib import Path
import os

x_mas_token = os.environ.get("FOTMOB_X_MAS", "")
if not x_mas_token:
    raise RuntimeError("Set FOTMOB_X_MAS environment variable before running")
headers = {"x-mas": x_mas_token}
league_id = 47
season_id = 36781
base = f"https://data.fotmob.com/stats/{league_id}/season/{season_id}"

STAT_KEYS = {
    "possession_percentage_team": "possession_pct",
    "accurate_pass_team": "passes_per_match",
    "touches_in_opp_box_team": "touches_in_opp_box",
    "poss_won_att_3rd_team": "poss_won_final_third",
    "interception_team": "interceptions",
    "total_tackle_team": "tackles",
    "fk_foul_lost_team": "fouls",
    "expected_goals_team": "xg_from_cdn",
    "big_chance_team": "big_chances",
    "_set_piece_goals_team": "set_piece_goals",
    "accurate_long_balls_team": "long_balls",
    "accurate_cross_team": "crosses",
}

def get_standings():
    url = f"https://www.fotmob.com/api/data/leagues?id={league_id}&season={season_id}"
    data = requests.get(url,headers=headers).json()
    tbl = data["table"][0]["data"]["table"]
    df_all = pd.DataFrame(tbl["all"]).rename(columns={"id":"team_id","name":"team_name"})
    df_xg = pd.DataFrame(tbl["xg"]).rename(columns={"teamId":"team_id"})
    return df_all.merge(
        df_xg[["team_id","xg","xgConceded","xPoints","xPosition","xgDiff","xgConcededDiff","xPointsDiff"]],
        on = "team_id",
        how = "left"
    )

def fetch_stats(stat_key,out_col):
    payload = requests.get(f"{base}/{stat_key}.json",headers=headers).json()
    rows = [{"team_id": e["TeamId"], out_col: e["StatValue"]}
            for tl in payload.get("TopLists",[])
            for e in tl.get("StatList",[])]
    return pd.DataFrame(rows)

#adding ppda from a different source: xgstat.com
external_ppda = {
    "Arsenal": 10.74, "Manchester City": 9.95, "Hull City": 17.95, "Coventry City": 17.57,
    "Crystal Palace": 15.47, "Aston Villa": 15.09, "Chelsea": 14.59, "Everton": 14.56,
    "Ipswich Town": 14.44, "Manchester United": 13.87, "Nottingham Forest": 12.81,
    "Fullham": 12.54, "AFC Bournemouth": 12.13, "Sunderland": 12.12,
    "Brentford": 11.57, "Leeds United": 10.86, "Liverpool": 9.66, "Newcastle United": 9.60,
    "Tottenham Hotspur": 8.88, "Brighton & Hove Albion": 7.69 }


def main():
    df = get_standings()
    for key, col in STAT_KEYS.items():
        try:
            df = df.merge(fetch_stats(key,col),on="team_id",how="left")
            print(f"✓ {col}")
        except Exception as e:
            print(f"X {key}: {e}")

    df["xg_share"] = df["xg"] / (df["xg"] + df["xgConceded"])
    df["xg_per_touch"] = df["xg"] / df["touches_in_opp_box"]
    df["def_actions"] = df["tackles"] + df["interceptions"] + df["fouls"]
    league_mean_passes = df["passes_per_match"].mean()
    df["ppda_proxy"] = league_mean_passes / df["def_actions"]

    df["ppda_true"] = df["team_name"].map(external_ppda)
    missing = df[df["ppda_true"].isna()]["team_name"].tolist()

    Path("../data").mkdir(exist_ok=True)
    df.to_csv("data/pl_2026_27_team_stats.csv", index=False)
    print(f"\nSaved {len(df)} teams, {len(df.columns)} columns")

if __name__ == "__main__":
    main()

