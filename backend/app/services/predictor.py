"""
Simple but effective NBA win probability model.
Uses current season win% + home court advantage.
Later replaceable with a trained XGBoost / LightGBM model.
"""

from typing import Dict, List
import math


class SimplePredictor:
    """
    Baseline model:
    - Start from each team's current win percentage
    - Apply ~60% home-court advantage historically observed in NBA
    - Produce calibrated probabilities
    """

    HOME_ADVANTAGE = 0.04  # roughly +4 percentage points to home win prob

    def predict(self, game: Dict, standings: Dict[str, Dict]) -> Dict:
        home = game.get("home_team", "Home")
        away = game.get("away_team", "Away")

        home_stats = standings.get(home) or self._fuzzy_find(home, standings)
        away_stats = standings.get(away) or self._fuzzy_find(away, standings)

        home_wp = home_stats["win_pct"] if home_stats else 0.5
        away_wp = away_stats["win_pct"] if away_stats else 0.5

        # Simple strength ratio → logistic-style probability
        # Convert win% to "strength" then apply home boost
        home_strength = home_wp + self.HOME_ADVANTAGE
        away_strength = away_wp

        # Softmax-ish normalization so probs sum to 1
        total = home_strength + away_strength
        if total <= 0:
            home_prob = 0.5
        else:
            home_prob = home_strength / total

        # Mild shrinkage toward 0.5 for low sample / early season feel
        home_prob = 0.5 + (home_prob - 0.5) * 0.85
        home_prob = max(0.15, min(0.85, home_prob))
        away_prob = 1.0 - home_prob

        predicted = home if home_prob >= away_prob else away
        confidence = abs(home_prob - 0.5) * 2  # 0–1 scale

        home_record = f"{home_stats['wins']}-{home_stats['losses']}" if home_stats else "N/A"
        away_record = f"{away_stats['wins']}-{away_stats['losses']}" if away_stats else "N/A"

        return {
            "game_id": game.get("game_id", ""),
            "home_team": home,
            "away_team": away,
            "home_win_prob": round(home_prob, 3),
            "away_win_prob": round(away_prob, 3),
            "predicted_winner": predicted,
            "confidence": round(confidence, 3),
            "home_record": home_record,
            "away_record": away_record,
            "tipoff": game.get("tipoff"),
            "status": game.get("status", "Scheduled"),
        }

    def _fuzzy_find(self, name: str, standings: Dict) -> Dict | None:
        name_l = name.lower()
        for k, v in standings.items():
            if name_l in k.lower() or k.lower() in name_l:
                return v
        # Try last word (nickname)
        nick = name.split()[-1].lower()
        for k, v in standings.items():
            if nick in k.lower():
                return v
        return None
