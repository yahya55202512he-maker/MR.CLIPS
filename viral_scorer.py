

from dataclasses import dataclass
import re


@dataclass
class ViralScore:
    total: float
    hook: float
    emotion: float
    curiosity: float
    clarity: float
    replay: float


HOOK_WORDS = {
    "why", "how", "secret", "truth", "never", "impossible",
    "shocking", "wait", "actually", "mistake", "revealed"
}

EMOTION_WORDS = {
    "love", "hate", "fear", "cry", "angry", "happy",
    "terrifying", "amazing", "crazy", "worst", "best"
}

CURIOSITY_WORDS = {
    "but", "however", "until", "suddenly", "because",
    "what", "who", "mystery", "hidden", "finally"
}


def score_words(text, keywords):
    words = set(re.findall(r"\b[a-z]+\b", text.lower()))
    if not words:
        return 0.0
    return min(100.0, len(words & keywords) * 20.0)


def score_clarity(text):
    words = re.findall(r"\b\w+\b", text)
    if not words:
        return 0.0

    average_length = sum(map(len, words)) / len(words)
    return max(0.0, min(100.0, 110 - average_length * 12))


def score_replay(text):
    text = text.lower()
    score = 30.0

    if "..." in text or "?" in text:
        score += 20
    if any(word in text for word in ("wait", "again", "what just happened")):
        score += 30
    if len(text.split()) < 35:
        score += 20

    return min(100.0, score)


def analyze_moment(text):
    hook = score_words(text, HOOK_WORDS)
    emotion = score_words(text, EMOTION_WORDS)
    curiosity = score_words(text, CURIOSITY_WORDS)
    clarity = score_clarity(text)
    replay = score_replay(text)

    total = (
        hook * 0.25
        + emotion * 0.20
        + curiosity * 0.20
        + clarity * 0.15
        + replay * 0.20
    )

    return ViralScore(
        total=round(total, 2),
        hook=round(hook, 2),
        emotion=round(emotion, 2),
        curiosity=round(curiosity, 2),
        clarity=round(clarity, 2),
        replay=round(replay, 2),
    )


def rank_moments(moments):
    results = []

    for moment in moments:
        text = moment.get("text", "")
        score = analyze_moment(text)

        results.append({
            **moment,
            "viral_score": score.total,
            "score_details": score,
        })

    return sorted(
        results,
        key=lambda item: item["viral_score"],
        reverse=True,
    )
