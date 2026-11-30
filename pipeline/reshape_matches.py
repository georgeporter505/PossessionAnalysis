import pandas as pd

df = pd.read_csv("../data/pl_2026_27_match_data.csv")

home = pd.DataFrame({
    "match_id": df["match_id"],
    "team": df["home_team"], "team_id": df["home_team_id"],
    "opponent": df["away_team"], "is_home": True,
    "goals_for": df["home_score"], "goals_against": df["away_score"],
    "possession": df["home_ball_possession"],
    "xg_for": df["home_expected_goals"], "xg_against": df["away_expected_goals"],
    "passes": df["home_passes"], "opp_passes": df["away_passes"],
    "tackles": df["home_tackles"], "interceptions": df["home_interceptions"],
    "fouls": df["home_fouls_committed"],
    "touches_opp_box": df["home_touches_in_opposition_box"],
    "shots": df["home_total_shots"], "shots_on_target": df["home_shots_on_target"],
})

away = pd.DataFrame({
    "match_id": df["match_id"],
    "team": df["away_team"], "team_id": df["away_team_id"],
    "opponent": df["home_team"], "is_home": False,
    "goals_for": df["away_score"], "goals_against": df["home_score"],
    "possession": df["away_ball_possession"],
    "xg_for": df["away_expected_goals"], "xg_against": df["home_expected_goals"],
    "passes": df["away_passes"], "opp_passes": df["home_passes"],
    "tackles": df["away_tackles"], "interceptions": df["away_interceptions"],
    "fouls": df["away_fouls_committed"],
    "touches_opp_box": df["away_touches_in_opposition_box"],
    "shots": df["away_total_shots"], "shots_on_target": df["away_shots_on_target"],
})

long = pd.concat([home, away], ignore_index=True)
long["result"] = long.apply(
    lambda r: "W" if r.goals_for > r.goals_against
              else ("D" if r.goals_for == r.goals_against else "L"),
    axis=1)
long["points"] = long["result"].map({"W": 3, "D": 1, "L": 0})
long["xg_diff"] = long["xg_for"] - long["xg_against"]
long["ppda"] = long["opp_passes"] / (long["tackles"] + long["interceptions"] + long["fouls"])

long.to_csv("data/pl_2026_27_team_match.csv", index=False)
print(f"{len(long)} team-matches, columns: {list(long.columns)}")

long = pd.read_csv("../data/pl_2026_27_team_match.csv")
long["band"] = pd.cut(long["possession"], bins=[0, 35, 45, 55, 65, 100], include_lowest=True)

grp = long.groupby("band", observed=True).agg(
    matches=("result", "size"),
    wins=("result", lambda s: (s == "W").sum()),
    draws=("result", lambda s: (s == "D").sum()),
    losses=("result", lambda s: (s == "L").sum()),
    ppg=("points", "mean"),
    avg_xg_diff=("xg_diff", "mean"),
)
grp["win_%"] = (grp["wins"] / grp["matches"] * 100).round(1)
print(grp)