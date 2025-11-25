"""
fuzzy_context.py
Updated version with mood_map + fuzzy scoring.
"""

from typing import Union, Dict, Any
import numpy as np


def fuzzify_triangle(x: float, a: float, b: float, c: float) -> float:
    x = float(x)
    if x <= a or x >= c:
        return 0.0
    if a < x < b:
        return (x - a) / (b - a) if (b - a) != 0 else 0.0
    if b < x < c:
        return (c - x) / (c - b) if (c - b) != 0 else 0.0
    return 1.0 if x == b else 0.0


class FuzzyContext:

    def __init__(self):
        # Primary moods used by fuzzy engine
        self.primary_moods = ["sad", "neutral", "happy"]

        # Synonym mood map (what user selects)
        self.mood_map = {
            "sad": ["sad", "upset", "depressed", "down", "low", "unhappy", "bad", "terrible", "awful"],
            "neutral": [
                "neutral", "okay", "fine", "normal", "alright",
                "meh", "average", "ok"
            ],
            "happy": [
                "happy", "joyful", "good", "excited", "great", "amazing",
                "positive", "energetic", "cheerful"
            ],
        }

        # Reverse lookup dict for mood synonyms
        self.reverse_mood_map = {}
        for primary, words in self.mood_map.items():
            for w in words:
                self.reverse_mood_map[w.lower()] = primary

        # Fuzzy parameters
        self.mood_params = {
            "sad": (0.0, 0.0, 5.0),
            "neutral": (2.5, 5.0, 7.5),
            "happy": (5.0, 10.0, 10.0),
        }

        self.temp_params = {
            "cold": (-10.0, 0.0, 10.0),
            "moderate": (8.0, 18.0, 28.0),
            "hot": (25.0, 35.0, 45.0),
        }

        self.mood_centers = {"sad": 0.0, "neutral": 5.0, "happy": 10.0}
        self.temp_centers = {"cold": 0.0, "moderate": 1.0, "hot": 0.0}

    # -------------------------------------
    # Mood mapping + fuzzification
    # -------------------------------------
    def map_mood(self, mood: str) -> str:
        m = mood.lower().strip()
        return self.reverse_mood_map.get(m, "neutral")

    def fuzzify_mood(self, mood: Union[str, int, float]) -> Dict[str, float]:

        # Mood from string → map it
        if isinstance(mood, str):
            primary = self.map_mood(mood)
            return {k: (1.0 if k == primary else 0.0) for k in self.primary_moods}

        # Numeric mood (0..10)
        mood_val = float(mood)
        memberships = {}
        for label, (a, b, c) in self.mood_params.items():
            memberships[label] = float(round(fuzzify_triangle(mood_val, a, b, c), 4))
        return memberships

    def defuzzify_mood(self, memberships: Dict[str, float]) -> float:
        num = 0.0
        den = 0.0
        for label, mu in memberships.items():
            center = self.mood_centers[label] / 10.0
            num += mu * center
            den += mu
        return num / den if den != 0 else 0.5

    # -------------------------------------
    # Temperature fuzzification
    # -------------------------------------
    def fuzzify_temperature(self, temp_c: float) -> Dict[str, float]:
        memberships = {}
        for label, (a, b, c) in self.temp_params.items():
            memberships[label] = float(round(fuzzify_triangle(temp_c, a, b, c), 4))
        return memberships

    def defuzzify_temperature(self, memberships: Dict[str, float]) -> float:
        num = 0.0
        den = 0.0
        for label, mu in memberships.items():
            center = self.temp_centers[label]
            num += mu * center
            den += mu
        return num / den if den != 0 else 0.5

    # -------------------------------------
    # Combined context
    # -------------------------------------
    def get_context_scores(
        self,
        mood: Union[str, int, float],
        temp_c: float,
        humidity: float = None,
        mood_weight: float = 0.6,
        debug: bool = False
    ) -> Dict[str, Any]:

        mood_members = self.fuzzify_mood(mood)
        mood_score = self.defuzzify_mood(mood_members)

        temp_members = self.fuzzify_temperature(temp_c)
        weather_score = self.defuzzify_temperature(temp_members)

        context_score = (mood_weight * mood_score) + (1 - mood_weight) * weather_score

        result = {
            "mood_score": round(mood_score, 4),
            "weather_score": round(weather_score, 4),
            "context_score": round(context_score, 4),
        }

        if debug:
            result["mood_memberships"] = mood_members
            result["temp_memberships"] = temp_members

        return result
