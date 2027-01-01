"""
AI Sports Predictor - NBA Backend
FastAPI service that fetches live NBA data and returns predictions.
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timedelta
import logging

from .services.nba_data import NBADataService
from .services.predictor import SimplePredictor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="AI Sports Predictor - NBA",
    description="NBA match predictions powered by live data + ML",
    version="0.1.0",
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


class PredictionResponse(BaseModel):
    game_id: str
    home_team: str
    away_team: str
    home_win_prob: float
    away_win_prob: float
    predicted_winner: str
    confidence: float
    home_record: str
    away_record: str
    tipoff: Optional[str] = None
    status: str = "Scheduled"


class StandingsTeam(BaseModel):
    team: str
    wins: int
    losses: int
    win_pct: float
    conference: str
    rank: int


@app.get("/")
def root():
    return {
        "app": "AI Sports Predictor - NBA",
        "status": "online",
        "season": "2026-27",
        "endpoints": ["/health", "/standings", "/games/today", "/games/upcoming", "/predict/{game_id}"],
    }


@app.get("/health")
def health():
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat()}


@app.get("/standings", response_model=List[StandingsTeam])
def get_standings():
    try:
        return nba_service.get_standings()
    except Exception as e:
        logger.exception("Failed to fetch standings")
        raise HTTPException(status_code=502, detail=str(e))


@app.get("/games/today")
def games_today():
    try:
        return nba_service.get_games_for_date(datetime.utcnow().date())
    except Exception as e:
        logger.exception("Failed to fetch today's games")
        raise HTTPException(status_code=502, detail=str(e))


@app.get("/games/upcoming")
def games_upcoming(days: int = 3):
    try:
        return nba_service.get_upcoming_games(days=days)
    except Exception as e:
        logger.exception("Failed to fetch upcoming games")
        raise HTTPException(status_code=502, detail=str(e))


@app.get("/predict/upcoming", response_model=List[PredictionResponse])
def predict_upcoming(days: int = 2):
    """Return predictions for upcoming games (next N days)."""
    try:
        games = nba_service.get_upcoming_games(days=days)
        standings = {s["team"]: s for s in nba_service.get_standings()}
        results = []
        for g in games:
            pred = predictor.predict(g, standings)
            results.append(pred)
        return results
    except Exception as e:
        logger.exception("Prediction failed")
        raise HTTPException(status_code=502, detail=str(e))


@app.get("/predict/{game_id}", response_model=PredictionResponse)
def predict_game(game_id: str):
    try:
        game = nba_service.get_game_by_id(game_id)
        if not game:
            raise HTTPException(status_code=404, detail="Game not found")
        standings = {s["team"]: s for s in nba_service.get_standings()}
        return predictor.predict(game, standings)
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Prediction failed")
        raise HTTPException(status_code=502, detail=str(e))
