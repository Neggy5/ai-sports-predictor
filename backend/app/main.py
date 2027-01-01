"""
AI Sports Predictor — Multi-sport backend (NBA / NFL / MLB).
Moneyline + handicap (spread) + totals (over/under) + NBA player props.
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional, Dict
from datetime import datetime, timedelta
import logging

from .services.nba_data import NBADataService
from .services.predictor import SimplePredictor
from .services.balldontlie import BallDontLieService, VALID_SPORTS
from .services.markets import predict_markets, player_props, PROP_STATS

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="AI Sports Predictor",
    description="NBA / NFL / MLB predictions: moneyline, spreads, totals, player props",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

nba_service = NBADataService()
predictor = SimplePredictor()
bdl = BallDontLieService()


@app.get("/")
def root():
    return {
        "app": "AI Sports Predictor",
        "status": "online",
        "sports": list(VALID_SPORTS),
        "bdl_enabled": bdl.enabled,
        "endpoints": [
            "/health", "/standings?sport=", "/games/today?sport=", "/games/upcoming?sport=",
            "/predict/upcoming?sport=", "/predict/{game_id}",
            "/props/{game_id}", "/propstats",
        ],
    }


@app.get("/health")
def health():
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat(), "bdl": bdl.enabled}


@app.get("/standings")
def standings(sport: str = "nba"):
    if sport not in VALID_SPORTS:
        raise HTTPException(400, f"sport must be one of {VALID_SPORTS}")
    try:
        if sport == "nba":
            return nba_service.get_standings()
        stats = bdl.team_scoring(sport)
        out = [
            {"team": t, **s} for t, s in sorted(stats.items(), key=lambda kv: -kv[1]["win_pct"])
        ]
        for i, r in enumerate(out):
            r["rank"] = i + 1
            r["conference"] = ""
        return out
    except Exception as e:
        logger.exception("standings failed")
        raise HTTPException(502, str(e))


@app.get("/games/today")
def games_today(sport: str = "nba"):
    if sport not in VALID_SPORTS:
        raise HTTPException(400, f"sport must be one of {VALID_SPORTS}")
    try:
        if sport == "nba":
            return nba_service.get_games_for_date(datetime.utcnow().date())
        return [g for g in bdl.normalize_games(sport, 1)]
    except Exception as e:
        raise HTTPException(502, str(e))


@app.get("/games/upcoming")
def games_upcoming(days: int = 3, sport: str = "nba"):
    if sport not in VALID_SPORTS:
        raise HTTPException(400, f"sport must be one of {VALID_SPORTS}")
    try:
        if sport == "nba":
            return nba_service.get_upcoming_games(days=days)
        return [g for g in bdl.normalize_games(sport, days) if not g["is_final"]]
    except Exception as e:
        raise HTTPException(502, str(e))


def _markets_for(game: Dict, sport: str) -> Dict:
    stats = bdl.team_scoring(sport) if sport != "nba" else None
    if sport == "nba":
        # NBA scoring stats from bdl too when key present; standings fallback otherwise
        stats = bdl.team_scoring("nba") if bdl.enabled else None
        standings = {s["team"]: s for s in nba_service.get_standings()}
        hs = (stats or {}).get(game.get("home_team")) or standings.get(game.get("home_team"))
        as_ = (stats or {}).get(game.get("away_team")) or standings.get(game.get("away_team"))
        return predict_markets(game, hs, as_, "nba")
    return predict_markets(
        game, stats.get(game.get("home_team")), stats.get(game.get("away_team")), sport)


@app.get("/predict/upcoming")
def predict_upcoming(days: int = 2, sport: str = "nba"):
    if sport not in VALID_SPORTS:
        raise HTTPException(400, f"sport must be one of {VALID_SPORTS}")
    try:
        if sport == "nba":
            games = nba_service.get_upcoming_games(days=days)
            standings = {s["team"]: s for s in nba_service.get_standings()}
            out = []
            for g in games:
                p = predictor.predict(g, standings)
                p.update(_markets_for(g, "nba"))
                out.append(p)
            return out
        games = [g for g in bdl.normalize_games(sport, days) if not g["is_final"]]
        stats = bdl.team_scoring(sport)
        out = []
        for g in games:
            hs, as_ = stats.get(g["home_team"]), stats.get(g["away_team"])
            hp = hs["win_pct"] if hs else 0.5
            ap = as_["win_pct"] if as_ else 0.5
            prob = min(0.9, max(0.1, 0.5 + (hp / (hp + ap) - 0.5) * 0.85))
            out.append({
                "game_id": g["game_id"], "sport": sport,
                "home_team": g["home_team"], "away_team": g["away_team"],
                "home_win_prob": round(prob, 3), "away_win_prob": round(1 - prob, 3),
                "predicted_winner": g["home_team"] if prob >= 0.5 else g["away_team"],
                "confidence": round(abs(prob - 0.5) * 2, 3),
                "home_record": f"{hs['wins']}-{hs['losses']}" if hs else "N/A",
                "away_record": f"{as_['wins']}-{as_['losses']}" if as_ else "N/A",
                "tipoff": g.get("tipoff"), "status": g.get("status", "Scheduled"),
                **_markets_for(g, sport),
            })
        return out
    except Exception as e:
        logger.exception("predict failed")
        raise HTTPException(502, str(e))


@app.get("/predict/{game_id}")
def predict_game(game_id: str, sport: str = "nba"):
    try:
        if sport == "nba":
            game = nba_service.get_game_by_id(game_id)
            if not game:
                raise HTTPException(404, "Game not found")
            standings = {s["team"]: s for s in nba_service.get_standings()}
            p = predictor.predict(game, standings)
            p.update(_markets_for(game, "nba"))
            return p
        games = bdl.normalize_games(sport, 3)
        game = next((g for g in games if str(g["game_id"]) == game_id), None)
        if not game:
            raise HTTPException(404, "Game not found")
        return _predict_single(game, sport)
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("predict game failed")
        raise HTTPException(502, str(e))


def _predict_single(game: Dict, sport: str) -> Dict:
    res = predict_upcoming(days=3, sport=sport)
    for r in res:
        if str(r["game_id"]) == str(game["game_id"]):
            return r
    return {}


@app.get("/propstats")
def propstats():
    return {"stats": [{"key": k, "label": l} for k, l, _ in PROP_STATS]}


@app.get("/props/{game_id}")
def props_for_game(game_id: str, top_n: int = 5):
    """NBA individual player over/under props for a specific game."""
    if not bdl.enabled:
        raise HTTPException(503, "BALLDONTLIE_API_KEY not configured")
    try:
        game = nba_service.get_game_by_id(game_id)
        if not game:
            games = bdl.normalize_games("nba", 3)
            game = next((g for g in games if str(g["game_id"]) == game_id), None)
        if not game:
            raise HTTPException(404, "Game not found")
        home, away = game["home_team"], game["away_team"]
        rows = bdl.player_season_avgs(datetime.utcnow().year)
        if not rows:
            rows = bdl.player_season_avgs(datetime.utcnow().year - 1)
        relevant = [
            r for r in rows
            if (r.get("team") or {}).get("full_name") in (home, away)
            or (r.get("team") or {}).get("abbreviation") in (home, away)
        ]
        props = player_props(relevant, top_n=top_n)
        return {
            "game_id": game_id, "home_team": home, "away_team": away,
            "season": datetime.utcnow().year, "players": props,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("props failed")
        raise HTTPException(502, str(e))
