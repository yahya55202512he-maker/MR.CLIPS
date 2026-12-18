
"""
MR.CLIPS - Viral Moment Scorer
Ranks video moments using engagement, retention,
hook strength, emotional impact and replay potential.
"""

from dataclasses import dataclass, asdict
from typing import Optional
import re


@dataclass
class ViralScore:
    total: float
    hook: float
    emotion: float
    clarity: float
    curiosity: float
    replay: float
    duration: float
    reasons: list

    def to_dict(self):
        return asdict(self)


HOOK_PATTERNS = [
    r"\b(you won't believe|the truth is|here's why)\b",
    r"\b(never do this|don't make this mistake)\b",
    r"\b(the biggest mistake|the secret|the problem)\b",
    r"\b(what happened next|wait until|listen to this)\b",
    r"\b(how to|why does|what if)\b",
]

EMOTION_PATTERNS = {
    "surprise": [
        "unbelievable", "shocking", "unexpected",
        "insane", "crazy", "wow", "seriously"
    ],
    "conflict": [
        "wrong", "fight", "argument", "disagree",
        "mistake", "fail", "hate"
    ],
    "excitement": [
        "amazing", "incredible", "legendary",
        "best", "win", "perfect", "finally"
    ],
}


def clamp(value, low=0.0, high=100.0):
    return max(low, min(high, value))


def score_hook(text: str) -> float:
    text = text.lower()
    score = 20.0

    for pattern in HOOK_PATTERNS:
        if re.search(pattern, text):
            score += 15

    if "?" in text:
        score += 10

    if "!" in text:
        score += 5

    words = text.split()

    if 5 <= len(words) <= 18:
        score += 15

    return clamp(score)


def score_emotion(text: str) -> float:
    text = text.lower()
    score = 20.0

    for words in EMOTION_PATTERNS.values():
        matches = sum(1 for word in words if word in text)
        score += min(matches * 12, 30)

    if "!" in text:
        score += 10

    return clamp(score)


def score_clarity(text: str) -> float:
    words = text.split()

    if not words:
        return 0

    score = 50.0

    if len(words) >= 8:
        score += 15

    if len(words) <= 80:
        score += 15

    if text.strip()[-1:] in ".!?":
        score += 10

    return clamp(score)


def score_curiosity(text: str) -> float:
    text = text.lower()
    score = 25.0

    curiosity_words = [
        "why", "how", "secret", "truth",
        "reason", "actually", "imagine",
        "what if", "but then", "until"
    ]

    for word in curiosity_words:
        if word in text:
            score += 8

    return clamp(score)


def score_replay(text: str) -> float:
    text = text.lower()

    patterns = [
        "again", "watch this", "look closely",
        "did you see", "listen carefully",
        "rewind", "one more time"
    ]

    score = 30.0

    for pattern in patterns:
        if pattern in text:
            score += 12

    return clamp(score)


def score_duration(duration: float) -> float:
    if duration <= 0:
        return 0

    if 20 <= duration <= 40:
        return 100

    if 15 <= duration < 20:
        return 85

    if 40 < duration <= 50:
        return 90

    if 50 < duration <= 60:
        return 70

    if 10 <= duration < 15:
        return 60

    return 30


def analyze_moment(
    transcript: str,
    duration: float,
    retention: Optional[float] = None,
    engagement_rate: Optional[float] = None,
) -> ViralScore:

    hook = score_hook(transcript)
    emotion = score_emotion(transcript)
    clarity = score_clarity(transcript)
    curiosity = score_curiosity(transcript)
    replay = score_replay(transcript)
    duration_score = score_duration(duration)

    # Engagement and retention are optional.
    # Missing analytics are not treated as real measurements.
    total = (
        hook * 0.25
        + emotion * 0.15
        + clarity * 0.15
        + curiosity * 0.15
        + replay * 0.10
        + duration_score * 0.20
    )

    reasons = []

    if hook >= 70:
        reasons.append("Strong opening hook")

    if emotion >= 65:
        reasons.append("Emotional or surprising moment")

    if curiosity >= 60:
        reasons.append("Creates curiosity")

    if replay >= 60:
        reasons.append("Potential replay moment")

    if duration_score >= 85:
        reasons.append("Good short-form duration")

    # Analytics can adjust the score only when supplied.
    if retention is not None:
        total = total * 0.9 + clamp(retention) * 0.1

    if engagement_rate is not None:
        total = total * 0.9 + clamp(engagement_rate) * 0.1

    return ViralScore(
        total=round(clamp(total), 2),
        hook=round(hook, 2),
        emotion=round(emotion, 2),
        clarity=round(clarity, 2),
        curiosity=round(curiosity, 2),
        replay=round(replay, 2),
        duration=round(duration_score, 2),
        reasons=reasons,
    )


def rank_moments(moments: list) -> list:
    ranked = []

    for moment in moments:
        result = analyze_moment(
            transcript=moment.get("transcript", ""),
            duration=float(moment.get("duration", 0)),
            retention=moment.get("retention"),
            engagement_rate=moment.get("engagement_rate"),
        )

        ranked.append({
            **moment,
            "viral_score": result.total,
            "viral_analysis": result.to_dict(),
        })

    return sorted(
        ranked,
        key=lambda item: item["viral_score"],
        reverse=True,
    )
