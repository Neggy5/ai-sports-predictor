"""
Multi-sport data layer via balldontlie API v1 (NBA / NFL / MLB).
Requires BALLDONTLIE_API_KEY env var. Falls back gracefully (empty data).
"""

import os
import time
import logging
from datetime import datetime, timedelta, date
from typing import Dict, List, Optional

import httpx

logger = logging.getLogger(__name__)

API_BASE = "https://api.balldontlie.io"
SPORT_PATH = {
    "nba": "/v1/basketball/nba",
    "nfl": "/v1/football/nfl",
    "mlb": "/v1/baseball/mlb",
}
VALID_SPORTS = ("nba", "nfl", "mlb")


class BallDontLieService:
    def __init__(self):
        self._key = os.environ.get("BALLDONTLIE_API_KEY", "")
        self._cache: Dict[str, tuple] = {}  # key -> (ts, data)

    @property
    def enabled(self) -> bool:
        return bool(self._key)

    def _ttl_cache(self, key: str, ttl: int, fn):
        now = time.time()
        hit = self._cache.get(key)
        if hit and (now - hit[0]) < ttl:
            return hit[1]
        data = fn()
        self._cache[key] = (now, data)
        return data

    def _get(self, path: str, params: Dict = None) -> Dict:
        if not self.enabled:
            return {}
        r = httpx.get(
            f"{API_BASE}{path}",
            params=params or {},
            headers={"Authorization": self._key},
            timeout=20,
        )
        r.raise_for_status()
        return r.json()

    # ---------- games ----------
    def get_games(self, sport: str, days: int = 3) -> List[Dict]:
        """Upcoming + recent finished games for season stats."""
        out = []

        def fetch():
            today = datetime.utcnow().date()
            dates = [(today + timedelta(days=i)).isoformat() for i in range(days)]
            try:
                j = self._get(f"{SPORT_PATH[sport]}/games", {"dates[]": ",".join(dates), "per_page": 100})
                out.extend(j.get("data", []))
            except Exception as e:
                logger.warning("bdl games %s: %s", sport, e)
            # a few finished games for team scoring stats
            try:
                j = self._get(f"{SPORT_PATH[sport]}/games", {
                    "start_date": (date.today() - timedelta(days=45)).isoformat(),
                    "end_date": date.today().isoformat(),
                    "per_page": 100,
                    "cursor": None,
                })
                out.extend(j.get("data", []))
                cur = j.get("meta", {}).get("next_cursor")
                pages = 0
                while cur and pages < 3:
                    j = self._get(f"{SPORT_PATH[sport]}/games", {
                        "start_date": (date.today() - timedelta(days=45)).isoformat(),
                        "end_date": date.today().isoformat(),
                        "per_page": 100,
                        "cursor": cur,
                    })
                    out.extend(j.get("data", []))
                    cur = j.get("meta", {}).get("next_cursor")
                    pages += 1
            except Exception as e:
                logger.warning("bdl recent %s: %s", sport, e)
            return out

        return self._ttl_cache(f"games:{sport}:{days}", 600, fetch)

    def normalize_games(self, sport: str, days: int = 3) -> List[Dict]:
        games = self.get_games(sport, days)
        today = datetime.utcnow().date()
        out = []
        seen = set()
        for g in games:
            gid = str(g.get("id", ""))
            if not gid or gid in seen:
                continue
            seen.add(gid)
            status = str(g.get("status", "")).lower()
            is_final = status in ("final", "ft", "status_final", "finished")
            gs = str(g.get("date", ""))[:10]
            try:
                gdate = date.fromisoformat(gs)
            except Exception:
                continue
            if not is_final and gdate > today + timedelta(days=max(0, days - 1)):
                continue
            if not is_final and gdate < today:
                continue
            home, away = g.get("home_team") or {}, g.get("visitor_team") or {}
            out.append({
                "game_id": gid,
                "sport": sport,
                "home_team": home.get("full_name") or home.get("name") or "Home",
                "away_team": away.get("full_name") or away.get("name") or "Away",
                "home_score": g.get("home_team_score"),
                "away_score": g.get("visitor_team_score"),
                "status": "Final" if is_final else (g.get("status") or "Scheduled"),
                "date": gs,
                "tipoff": g.get("date"),
                "is_final": is_final,
            })
        return out

    # ---------- team scoring stats from finished games ----------
    def team_scoring(self, sport: str) -> Dict[str, Dict]:
        def compute():
            games = self.get_games(sport, 3)
            stats: Dict[str, Dict] = {}
            for g in games:
                if not g.get("is_final"):
                    continue
                h, a = g.get("home_team") or {}, g.get("visitor_team") or {}
                hs, as_ = g.get("home_team_score"), g.get("visitor_team_score")
                if hs is None or as_ is None:
                    continue
                hn = h.get("full_name") or h.get("name")
                an = a.get("full_name") or a.get("name")
                for name, pf, pa in ((hn, hs, as_), (an, as_, hs)):
                    if not name:
                        continue
                    s = stats.setdefault(name, {"pf": 0, "pa": 0, "gp": 0, "w": 0, "l": 0})
                    s["pf"] += pf
                    s["pa"] += pa
                    s["gp"] += 1
                    if pf > pa:
                        s["w"] += 1
                    else:
                        s["l"] += 1
            out = {}
            for name, s in stats.items():
                if s["gp"] < 2:
                    continue
                gp = s["gp"]
                out[name] = {
                    "ppg": round(s["pf"] / gp, 1),
                    "papg": round(s["pa"] / gp, 1),
                    "gp": gp,
                    "wins": s["w"],
                    "losses": s["l"],
                    "win_pct": round(s["w"] / gp, 3),
                }
            return out

        return self._ttl_cache(f"scoring:{sport}", 900, compute)

    # ---------- NBA player season averages (for props) ----------
    def player_season_avgs(self, season: int, player_ids: List[int] = None) -> List[Dict]:
        params: Dict = {"season": season, "per_page": 100}
        if player_ids:
            params["player_ids[]"] = ",".join(str(i) for i in player_ids)
        try:
            j = self._get(f"{SPORT_PATH['nba']}/season_avg/{season}", params)
        except Exception as e:
            logger.warning("bdl season_avg: %s", e)
            return []
        rows = j.get("data", [])
        cur = j.get("meta", {}).get("next_cursor")
        pages = 0
        while cur and pages < 6 and not player_ids:
            try:
                j = self._get(f"{SPORT_PATH['nba']}/season_avg/{season}", {**params, "cursor": cur})
                rows.extend(j.get("data", []))
                cur = j.get("meta", {}).get("next_cursor")
                pages += 1
            except Exception:
                break
        return rows

    def nba_players(self) -> List[Dict]:
        def fetch():
            rows = []
            cur = None
            for _ in range(3):
                params = {"per_page": 100}
                if cur:
                    params["cursor"] = cur
                j = self._get("/v1/players", params)
                rows.extend(j.get("data", []))
                cur = j.get("meta", {}).get("next_cursor")
                if not cur:
                    break
            return rows

        return self._ttl_cache("players", 86400, fetch)
