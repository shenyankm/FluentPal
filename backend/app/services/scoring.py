import re

FILLERS = {"um", "uh", "er", "ah", "like", "you know"}


def words(text: str) -> list[str]:
    return re.findall(r"[A-Za-z']+", text.lower())


def repetition_count(tokens: list[str]) -> int:
    count = 0
    for previous, current in zip(tokens, tokens[1:], strict=False):
        if previous == current:
            count += 1
    return count


def word_error_rate(reference: str, hypothesis: str) -> float:
    ref = words(reference)
    hyp = words(hypothesis)
    if not ref:
        return 0.0
    previous = list(range(len(hyp) + 1))
    for i, ref_word in enumerate(ref, start=1):
        current = [i]
        for j, hyp_word in enumerate(hyp, start=1):
            cost = 0 if ref_word == hyp_word else 1
            current.append(
                min(
                    current[j - 1] + 1,
                    previous[j] + 1,
                    previous[j - 1] + cost,
                )
            )
        previous = current
    return previous[-1] / len(ref)


def assess_pronunciation(
    text: str,
    *,
    reference_text: str | None = None,
    duration_sec: float = 5.0,
    pause_sec: float = 0.5,
) -> dict:
    tokens = words(text)
    duration = max(duration_sec, 1.0)
    speech_rate = len(tokens) / duration * 60
    pause_ratio = min(max(pause_sec / duration, 0), 1)
    filler_count = sum(1 for token in tokens if token in FILLERS)
    repeated = repetition_count(tokens)
    completeness = 1.0
    if reference_text:
        completeness = max(0.0, 1.0 - word_error_rate(reference_text, text))
    # When nothing is recognized (silence or a non-speech tone) there is no
    # speech to judge as intelligible, so the score must not read high while
    # speech_rate and completeness sit at zero. Keep the metrics consistent.
    intelligibility = max(0.2, 1.0 - (filler_count + repeated) * 0.05 - pause_ratio * 0.4) if tokens else 0.0
    pace_score = 1.0 - min(abs(speech_rate - 130) / 130, 1.0) * 0.35
    score = round(max(0, min(100, (completeness * 0.35 + intelligibility * 0.35 + pace_score * 0.3) * 100)), 1)
    return {
        "speech_rate_wpm": round(speech_rate, 1),
        "pause_ratio": round(pause_ratio, 2),
        "filler_count": filler_count,
        "repetition_count": repeated,
        "completeness": round(completeness, 2),
        "intelligibility": round(intelligibility, 2),
        "score": score,
        "feedback": {
            "pace": "Good pace" if 95 <= speech_rate <= 165 else "Adjust speaking pace",
            "clarity": ("Clear enough for conversation" if intelligibility >= 0.75 else "Reduce fillers and repeated words"),
        },
    }
