import streamlit as st
import pandas as pd
import plotly.express as px
import numpy as np
import plotly.graph_objs as go
STEEL_CORAL = ["#2c5d8f", "#ff7f50"]
st.set_page_config(page_title="PL 2026/27 - Possession Value", layout="wide")


@st.cache_data
def load_data():
    df = pd.read_csv("data/pl_2026_27_team_stats.csv")
    df["ppg"] = df["pts"]/df["played"]
    df["xg_diff"] = df["xg"] - df["xgConceded"]
    return df
df = load_data()

st.sidebar.header("Controls")
all_teams = sorted(df["team_name"].unique())
highlight = st.sidebar.multiselect("Highlight teams", all_teams,default=[])
min_pts = st.sidebar.slider("Minimum points",0,int(df["pts"].max()),0)
df = df[df["pts"] >= min_pts].copy()

def colour_for(team):
    if not highlight:
        return "ALL teams"
    return team if team in highlight else "Other"
df["group"] = df["team_name"].apply(colour_for)

st.title("The Decline of Possession? | Premier League 2026/27")
st.caption(f"{len(df)} teams . {int(df['played'].max())} matchweeks . Data: FotMob · PPDA: external source (full-pitch defensive actions)")
st.markdown(""" This is a look into the position of possession in the current Premier League Season. Anecdotally I noticed 
Brighton tended to struggle in matches where they retained a high possession stat. Combined with a general feel of a decline
in possession based styles of play claimed by match pundits across the country, this makes for an interesting topic to attempt to analyse statistically
\n\n Presented below are 6 tabs exploring different metrics describing the success and style of possession we see in today's league,
mostly focusing on the juxtaposition of game control vs chance creation""")
c1,c2,c3,c4 = st.columns(4)
@st.cache_data
def load_long():
    return pd.read_csv("data/pl_2026_27_team_match.csv")

long = load_long()
threshold = 55
dom = long[long["possession"] > threshold]
dom_win_rate = (dom["result"] == "W").mean() * 100

c1.metric(
    f"Win rate · >{threshold}% possession",
    f"{dom_win_rate:.1f}%",
    help=f"{len(dom)} team-matches above {threshold}% possession",
)
dominant = long[long["possession"] > 60]
sterile_pct = (dominant["result"] != "W").mean() * 100
c2.metric(
    "Avg touches in opp. box",
    f"{long['touches_opp_box'].mean():.1f}",
    help="Per team per match",
)
c3.metric("Avg xG per touch (opp box)", f"{df['xg_per_touch'].mean():.3f}")
c4.metric("Avg PPDA", f"{df['ppda_true'].mean():.2f}", help="Lower = more aggressive pressing")


tab_winrate, tab_territory, tab_efficiency, tab_pressing, tab_conclusion, tab_data = st.tabs([
    "1 · Win rate by possession band",
    "2 · Possession vs Territory",
    "3 · Possession vs Efficiency",
    "4 · Possession vs Pressing Style",
    "5 · Conclusion",
    "6 · Data Table"
])

def scatter_with_midlines(x, y, x_label, y_label, size=None, color="pts",
                          color_label="Points", midlines=True, invert_y=False):
    use_group = bool(highlight)

    if use_group:
        df["label"] = df["team_name"].where(df["team_name"].isin(highlight), "")
        color_map = {t: px.colors.qualitative.Plotly[i % 10]
                     for i, t in enumerate(highlight)}
        color_map["All teams"] = "#cccccc"
        color_map["Other"] = "#dddddd"

        fig = px.scatter(
            df, x=x, y=y,
            text="label",
            size=size, color="group",
            color_discrete_map=color_map,
            hover_data=["team_name", "pts", "idx"],
            labels={x: x_label, y: y_label, color: "Team"},
        )
    else:
        df["label"] = df["shortName"] if "shortName" in df.columns else df["team_name"]
        fig = px.scatter(
            df, x=x, y=y,
            text="label",
            size=size, color=color,
            hover_data=["team_name", "pts", "idx"],
            labels={x: x_label, y: y_label, color: color_label},
            color_continuous_scale=STEEL_CORAL,
        )

    fig.update_traces(textposition="top center",
                      marker=dict(line=dict(width=1, color="white")))

    if midlines:
        xm, ym = df[x].mean(), df[y].mean()
        fig.add_vline(x=xm, line_dash="dash", line_color="gray", opacity=0.6)
        fig.add_hline(y=ym, line_dash="dash", line_color="gray", opacity=0.6)

    if invert_y:
        fig.update_yaxes(autorange="reversed")

    fig.update_layout(height=560, margin=dict(l=10, r=10, t=30, b=10))
    if not use_group:
        fig.update_layout(coloraxis_colorbar=dict(title=color_label))
    else:
        fig.update_layout(legend=dict(orientation="h", y=-0.15))

    return fig

with tab_territory:
    st.subheader("Where is the ball controlled?")
    st.markdown(
        "**X:** possession % · **Y:** touches in opposition box (territorial-control proxy "
        "for Field Tilt). Teams **high-right** convert possession into territory; "
        "**high-left** are the *sterile possession* quadrant."
        "\n\n A positive linear correlation is observed between possession and touches in the opposition box. On its own this implies that possession "
        " is effective at putting a team in the box, but not much else. The next tab looks at xG per touch in the box to attempt to give us some more insight."
    )
    st.plotly_chart(
        scatter_with_midlines(
            "possession_pct", "touches_in_opp_box",
            "Possession %", "Touches in opposition box",
            size = "xg", color="pts"
        ),
        use_container_width=True,
    )

with tab_efficiency:
    st.subheader("What does possession produce?")
    st.markdown(
        "**X:** possession % · **Y:** xG per touch in the opposition box. "
        "\n\n**Low possession + high xG** = direct, transition heavy teams. "
        "\n\n**High possession + low xG** = inefficiency in possession. "
        "\n\n This graph is slightly less direct, we can see Arsenal with their typical high-possession, low-risk play style sitting firmly in the bottom-right quadrant."
        " Bournemouth sits with an extremely high xG per touch in the box relative to their possession, reflective of their intense attacking playstyle. As an aggregate graph,"
        " it's hard to escape that top teams will on average have high possession and good results, but for the more ambitious mid table clubs such as Bournemouth, Leeds, "
        "Aston Villa a low-possession but high efficiency playstyle comes through. Brighton could be included here as well, whose possession stat may be inflated by matches with early red cards "
        "and games with early leads shifting tactical ideas. However this top-left quadrant is also scattered with many low-performing teams such as Crystal Palace and Ipswich, so what's the difference? Let's look at their pressing:"
    )
    st.plotly_chart(
        scatter_with_midlines(
            "possession_pct", "xg_per_touch",
            "Possession %", "xG per touch in the opp.box",
            size = "xg", color="pts"
        ),
        use_container_width=True,
    )

with tab_pressing:
    st.subheader("Why is possession so low? - proactive press vs passive block")
    st.markdown(
        "**X:** possession % \n\n **Y:** PPDA (lower = more pressing) \n\n "
        "**size:** possession won in final third. \n\n "
        "**Top-left** = proactive high-press, low-possession teams. "
        "**Bottom-left** = passive low block. \n\n "
        " This graph shows a slightly varied but almost linear relation between possession and PPDA. The top teams in the league sit solidly in the top-right quadrant, while bottom teams sit in the bottom-left."
        " At the top of the table, possession is clearly still winning football - Arsenal, City and Liverpool sit in the high-possession/low-PPDA corner and lead the league. The decline in possession's win rate doesn't appear to come from the top, but the middle of the possession distribution. Looking there, we see a definite relationship between lower PPDA and higher points totals."
        " Teams with low possession and low PPDA (Leeds, Brentford, Bournemouth, Newcastle) have more points than their high PPDA counterparts (Chelsea, Aston Villa, Ipswich, Crystal Palace)"
        "\n\n One defining feature here is the final third possession won. In the top left cluster Leeds, Brentford and Bournemouth sit with roughly the same possession and PPDA as Sunderland, Nottingham Forest, and at a stretch Newcastle, however judging by the size of each circle, the first 3 have considerably more of that high press in the final third, and have more points to show for it. The team with the most final third turnovers (Brighton) also have the lowest PPDA and the second most points. A low PPDA is not enough on its own, it is positionally dependant. If we had the event-level data available to track where passes and turnovers occur, we could analyse this further."
    )
    fig3 = scatter_with_midlines(
        "possession_pct","ppda_true",
        "Possession %", "PPDA (lower = more pressing)",
        size = "poss_won_final_third", color="ppg",color_label="Points per game",
        invert_y=True,
    )
    st.plotly_chart(fig3,use_container_width=True)

    st.markdown("**Ranked by points per game** (top 10):")
    st.dataframe(
        df.sort_values("ppg",ascending=False)
          .loc[:,["team_name","idx","pts","ppg","possession_pct",
                  "ppda_true","poss_won_final_third"]]
          .head(10),
        use_container_width=True, hide_index=True,

    )

with tab_data:
    st.subheader("Full dataset")
    cols = ["team_name","idx","xPosition","pts","played","wins","draws","losses",
            "possession_pct","touches_in_opp_box","xg","xgConceded","xPoints",
            "xg_per_touch","ppda_true","poss_won_final_third",
            "set_piece_goals","big_chances"]
    st.dataframe(df.sort_values("idx")[cols],use_container_width=True,hide_index=True)

    st.download_button(
        "Download CSV",
        data = df.to_csv(index=False).encode("utf-8"),
        file_name = "pl_2026_27_team_stats_processed.csv",
        mime = "text/csv",
    )

with tab_winrate:
    st.subheader("Does more possession actually win matches?")
    st.markdown(
        """Each match contributes two paired results, bucketed by each side's possession in
        the match. 
        \n\n Observing possession around the mean we see an inverse relationship between possession and win rate, falling from 46.6% win rate for possession between 35-45%, declining to 28.1% for possession between 55-65%, below the leagues 36.4% average.
        This is challenged by the extremes, where under 35% possession has the lowest win rate of 23.3% and above 65% possession has the highest of 50%. These buckets have the lowest population size, and so naturally have a large variance making them less statistically significant, but they cannot be ignored completely.
        It can also be considered that these extreme games tend to involve red cards or particular domination that changes the tactical landscape teams are placed in. 
          \n\n If we look to the table below the graph however we can see that xg  differential increases monotonically with possession. This relationship shows high possession to be linked with an increased number of chances, yet translates into fewer wins, and is explored in the next few tabs.
          """
    )

    BAND_ORDER = ["<35%", "35–45%", "45–55%", "55–65%", "65%+"]

    band_df = long.copy()
    band_df["band"] = pd.cut(
        band_df["possession"],
        bins=[0, 35, 45, 55, 65, 100],
        labels=BAND_ORDER,
        include_lowest=True,
    ).astype(str)

    summary = band_df.groupby("band", observed=True).agg(
        matches=("result", "size"),
        wins=("result", lambda s: (s == "W").sum()),
        ppg=("points", "mean"),
        avg_xg_diff=("xg_diff", "mean"),
    ).reset_index()

    # metrics
    summary["win_%"] = summary["wins"] / summary["matches"] * 100
    summary["se"] = np.sqrt(summary["win_%"] / 100 * (1 - summary["win_%"] / 100) / summary["matches"])
    summary["ci95"] = 1.96 * summary["se"] * 100
    summary["opacity"] = summary["matches"].apply(lambda n: 1.0 if n >= 45 else 0.45)
    summary["sample"] = summary["matches"].apply(lambda n: "Big" if n >= 45 else "Small")
    # ---- build ONE figure ----
    fig = px.bar(
        summary, x="band", y="win_%",
        text=summary["win_%"].round(1).astype(str) + "%",
        color="ppg", color_continuous_scale=STEEL_CORAL,
        pattern_shape="sample",
        pattern_shape_map={"Big": "", "Small": "/"},
        category_orders={"band": BAND_ORDER},
        labels={"band": "Possession band (%)", "win_%": "Win rate (%)", "ppg": "PPG"},
        hover_data={"matches": True, "avg_xg_diff": ":.2f"},
    )
    fig.update_layout(
        legend=dict(
            orientation="h",
            yanchor="bottom", y=1.02,
            xanchor="right", x=1,
            title_text="Sample size",
        ),
        coloraxis_colorbar=dict(
            title="PPG",
            yanchor="middle", y=0.5,
            len=0.75,
        ),
    )
    # error bars + faded extremes
    fig.update_traces(
        marker=dict(opacity=summary["opacity"].tolist()),
        error_y=dict(type="data", array=summary["ci95"].tolist(),
                     visible=True, color="rgba(80,80,80,0.8)",
                     thickness=1.5, width=6),
    )



    # n= labels under x ticks
    fig.update_xaxes(
        categoryorder="array",
        categoryarray=BAND_ORDER,
        tickmode="array",
        tickvals=BAND_ORDER)
    n_lookup=dict(zip(summary["band"], summary["matches"]))
    fig.update_xaxes(
        categoryorder="array",
        categoryarray=BAND_ORDER,
        tickmode="array",
        tickvals=BAND_ORDER,
        ticktext=[
            f"{b}<br><span style='font-size:10px;color:#888'>n={int(n_lookup[b])}</span>"
            for b in BAND_ORDER
        ],
    )

    # league-average reference line
    fig.add_hline(
        y=(long["result"] == "W").mean() * 100,
        line_dash="dash", line_color="gray",
        annotation_text="League avg win rate",
        annotation_position="top right",
    )

    fig.update_layout(height=520)

    # ---- plot ONCE ----
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Error bars = 95% CI. Faded bars = small sample (n < 45).")

    st.dataframe(summary[["band", "matches", "wins", "win_%", "ci95", "ppg", "avg_xg_diff"]],
                 hide_index=True, use_container_width=True)

with tab_conclusion:
    st.subheader("Conclusion")
    st.markdown("""
    Possession and its relative win rate seems to be in decline when you look at the surface level win rate stats,
    however the data here has told a more nuanced story than that. \n\n Teams with efficient possession, who create lots of chances and press aggressively when they lose it, (Manchester City, Liverpool, Brighton, Arsenal) show incredible success with the ball and lead the table.
    The driving issue in possession's overall declining win rate is twofold: the first seems to be the success of low-possession, high-pressing teams such as Bournemouth, Brentford and Leeds. These teams press high and create efficient chances without the ball, often winning games with the lower share of possession. The second is the lack of teeth in some teams attempting high possession play styles 
     - teams that dominate the ball (55-65%) without converting territory to chances. They win just 28.1% of their matches, 
    the second worst band in the league, despite averaging a positive xG differential. These teams are the vulnerable ones, caught in the middle of a shifting tactical landscape - too much of the ball to counterattack, but not enough skill at penetrating to break a block.
     \n\nPossession is still a winning factor in football games: the control derived from it will always create winning teams, Arsenal are the clearest example. The outcome of this analysis isn't that possession doesn't work, it's **who** it works for, and the growing success in alternative styles of play.""")