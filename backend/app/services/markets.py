"""
Betting-market style predictions: moneyline, handicap (spread), totals (over/under)
and NBA player props. Pure math — no external calls.
"""

import math
from typing import Dict, List, Optional

# home-court / home-field edge in points (approx league values)
HCA = {"nba": 2.5, "nfl": 1.8, "mlb": 0.25}
# typical game total baseline (used when we lack scoring data)
BASE_TOTAL = {"nba": 227.5, "nfl": 44.5, "mlb": 8.5}


def _logistic(diff: float, scale: float = 6.0) -> float:
    return 1.0 / (1.0 + math.pow(10, -diff / scale))


def predict_markets(game: Dict, home_stats: Optional[Dict], away_stats: Optional[Dict],
                    sport: str = "nba") -> Dict:
    """
    Returns market picks:
      - moneyline win prob (better model than plain win%: uses scoring diff when available)
      - projected margin & handicap pick (who covers a bookmaker-style line)
      - projected total & over/under pick
    """
    hca = HCA.get(sport, 2.0)

    if home_stats and away_stats and home_stats.get("ppg") and away_stats.get("ppg"):
        # offensive/defensive points model
        home_exp = (home_stats["ppg"] + away_stats["papg"]) / 2.0
        away_exp = (away_stats["ppg"] + home_stats["papg"]) / 2.0
        margin = (home_exp + hca / 2) - (away_exp - hca / 2)
        total = home_exp + away_exp
        # blend margin into win prob
        win_prob_home = min(0.93, max(0.07, _logistic(margin, scale=max(3.0, total * 0.045))))
    else:
        # fallback: win% based
        hp = (home_stats or {}).get("win_pct", 0.5) + 0.04
        ap = (away_stats or {}).get("win_pct", 0.5)
        win_prob_home = 0.5 + (hp / (hp + ap) - 0.5) * 0.85
        win_prob_home = min(0.85, max(0.15, win_prob_home))
        margin = (win_prob_home - 0.5) * (BASE_TOTAL.get(sport, 40) * 0.18)
        total = BASE_TOTAL.get(sport, 40)

    home = game.get("home_team", "Home")
    away = game.get("away_team", "Away")

    # --- handicap (spread) ---
    fav, dog = (home, away) if margin >= 0 else (away, home)
    raw_line = abs(margin)
    spread_line = math.floor(raw_line * 2) / 2  # bookmaker-style .5 lines
    # small edge threshold — only pick ATS when projection clears the line
    spread_pick = None
    spread_edge = raw_line - spread_line
    if spread_line >= 0.5:
        spread_pick = f"{fav} -{spread_line:g}"
        if spread_edge < 0.5:
            spread_pick = f"{dog} +{spread_line:g}"  # value on the dog

    # --- totals (over/under) ---
    total_line = math.floor(total * 2) / 2 + 0.5
    total_pick = "OVER" if total >= total_line else "UNDER"
    total_edge = abs(total - total_line)

    return {
        "projected_spread": round(margin, 1),       # + = home favored
        "spread_line": spread_line,
        "spread_pick": spread_pick,
        "spread_edge": round(spread_edge, 1),
        "projected_total": round(total, 1),
        "total_line": total_line,
        "total_pick": total_pick,
        "total_edge": round(total_edge, 1),
        "model": "scoring" if home_stats and away_stats else "winpct-fallback",
    }


# ---------- player props ----------
PROP_STATS = [
    ("pts", "Points", 3.0),
    ("reb", "Rebounds", 2.2),
    ("ast", "Assists", 1.8),
]


def player_props(players: List[Dict], top_n: int = 5) -> List[Dict]:
    """
    Build over/under prop picks from season averages.
    players: rows from balldontlie season_avg, each with player info nested.
    Line = average rounded to nearest .5 (bookmaker style). Pick = over/under
    based on avg vs line + games-played sample confidence.
    """
    props = []
    for p in players:
        gp = p.get("games_played") or 0
        if gp < 3:
            continue
        name = " ".join(filter(None, [p.get("first_name") or (p.get("player") or {}).get("first_name"),
                                      p.get("last_name") or (p.get("player") or {}).get("last_name")]))
        team = p.get("team") or {}
        team_name = team.get("full_name") or team.get("abbreviation") or ""
        stat_rows = []
        for key, label, scale in PROP_STATS:
            avg = p.get(key)
            if avg is None or avg <= 0:
                continue
            line = math.floor(float(avg) * 2) / 2 + 0.5
            z = (float(avg) - line) / max(0.8, avg * 0.25)  # rough std ~25% of avg
            conf = min(0.9, max(0.35, 0.5 + z * 0.35)) * min(1.0, gp / 10.0 + 0.4)
            stat_rows.append({
                "stat": label,
                "season_avg": round(float(avg), 1),
                "line": line,
                "pick": "OVER" if float(avg) >= line else "UNDER",
                "confidence": round(conf, 2),
            })
        if not stat_rows:
            continue
        props.append({
            "player": name,
            "team": team_name,
            "games_played": gp,
            "props": sorted(stat_rows, key=lambda r: -r["confidence"])[:3],
        })
    props.sort(key=lambda r: -max(pp["confidence"] for pp in r["props"]))
    return props[:top_n]
