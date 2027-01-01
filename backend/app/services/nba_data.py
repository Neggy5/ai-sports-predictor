"""
NBA data layer using nba_api (stats.nba.com wrapper).
"""

from datetime import datetime, timedelta, date
from typing import List, Dict, Optional
import logging
import time

from nba_api.stats.endpoints import scoreboardv3, leaguestandingsv3
from nba_api.stats.static import teams as static_teams

logger = logging.getLogger(__name__)

_TEAMS = static_teams.get_teams()
TEAM_ID_TO_NAME = {t["id"]: t["full_name"] for t in _TEAMS}


class NBADataService:
    def __init__(self):
        self._standings_cache = None
        self._standings_ts = 0
        self._cache_ttl = 600

    def get_standings(self) -> List[Dict]:
        now = time.time()
        if self._standings_cache and (now - self._standings_ts) < self._cache_ttl:
            return self._standings_cache

        logger.info("Fetching league standings...")
        resp = leaguestandingsv3.LeagueStandingsV3(season="2026-27")
        df = resp.get_data_frames()[0]

        results = []
        for i, row in df.iterrows():
            team_name = str(row.get("TeamName") or "Unknown")
            full = None
            for t in _TEAMS:
                if t["nickname"] == team_name or team_name in t["full_name"]:
                    full = t["full_name"]
                    break
            results.append({
                "team": full or team_name,
                "wins": int(row.get("WINS") or 0),
                "losses": int(row.get("LOSSES") or 0),
                "win_pct": float(row.get("WinPCT") or 0.0),
                "conference": str(row.get("Conference") or ""),
                "rank": i + 1,
            })

        results.sort(key=lambda x: x["win_pct"], reverse=True)
        for i, r in enumerate(results):
            r["rank"] = i + 1

        self._standings_cache = results
        self._standings_ts = now
        return results

    def get_games_for_date(self, d: date) -> List[Dict]:
        date_str = d.strftime("%Y-%m-%d")
        logger.info(f"Fetching scoreboard for {date_str}")
        try:
            sb = scoreboardv3.ScoreboardV3(game_date=date_str)
            dfs = sb.get_data_frames()
            if not dfs:
                return []
            # ScoreboardV3 usually returns multiple frames; game header is often first or named
            games = []
            seen = set()
            for df in dfs:
                cols = [c.upper() for c in df.columns]
                if "GAME_ID" not in cols and "GAMEID" not in cols:
                    continue
                for _, row in df.iterrows():
                    row_dict = {str(k).upper(): v for k, v in row.items()}
                    gid = str(row_dict.get("GAME_ID") or row_dict.get("GAMEID") or "")
                    if not gid or gid in seen:
                        continue
                    seen.add(gid)
                    home_id = row_dict.get("HOME_TEAM_ID") or row_dict.get("HOMETEAMID")
                    away_id = row_dict.get("VISITOR_TEAM_ID") or row_dict.get("AWAY_TEAM_ID") or row_dict.get("AWAYTEAMID")
                    try:
                        home_name = TEAM_ID_TO_NAME.get(int(home_id), f"Team-{home_id}") if home_id else "Home"
                        away_name = TEAM_ID_TO_NAME.get(int(away_id), f"Team-{away_id}") if away_id else "Away"
                    except Exception:
                        home_name, away_name = "Home", "Away"
                    status = str(row_dict.get("GAME_STATUS_TEXT") or row_dict.get("GAMESTATUSTEXT") or "Scheduled")
                    games.append({
                        "game_id": gid,
                        "home_team": home_name,
                        "away_team": away_name,
                        "home_team_id": int(home_id) if home_id else None,
                        "away_team_id": int(away_id) if away_id else None,
                        "status": status,
                        "date": date_str,
                        "tipoff": None,
                    })
            return games
        except Exception as e:
            logger.error(f"Scoreboard error for {date_str}: {e}")
            return []

    def get_upcoming_games(self, days: int = 3) -> List[Dict]:
        all_games = []
        today = datetime.utcnow().date()
        for i in range(days):
            d = today + timedelta(days=i)
            games = self.get_games_for_date(d)
            all_games.extend(games)
            if i < days - 1:
                time.sleep(0.7)
        return all_games

    def get_game_by_id(self, game_id: str) -> Optional[Dict]:
        for i in range(-1, 4):
            d = datetime.utcnow().date() + timedelta(days=i)
            for g in self.get_games_for_date(d):
                if g["game_id"] == game_id:
                    return g
        return None
