import pytest
from backend.app.services.scoring import assess_pronunciation, repetition_count, word_error_rate, words


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Hello, WORLD!", ["hello", "world"]),
        ("I'm ready for real-world practice.", ["i'm", "ready", "for", "real", "world", "practice"]),
        ("123 ...", []),
        ("", []),
    ],
)
def test_words_tokenizes_punctuation_casing_contractions_and_empty_text(text: str, expected: list[str]) -> None:
    assert words(text) == expected


@pytest.mark.parametrize(
    ("tokens", "expected"),
    [
        ([], 0),
        (["hello"], 0),
        (["hello", "hello", "world", "world"], 2),
        (["hello", "world", "hello"], 0),
        (["um", "um", "um"], 2),
    ],
)
def test_repetition_count_only_counts_adjacent_repeated_words(tokens: list[str], expected: int) -> None:
    assert repetition_count(tokens) == expected


@pytest.mark.parametrize(
    ("reference", "hypothesis", "expected"),
    [
        ("", "extra words", 0.0),
        ("hello world", "hello world", 0.0),
        ("hello world", "hello brave world", 0.5),
        ("hello brave world", "hello world", 1 / 3),
        ("hello world", "hello there", 0.5),
        ("please speak clearly", "please talk slowly now", 1.0),
    ],
)
def test_word_error_rate_handles_empty_exact_and_edit_operations(reference: str, hypothesis: str, expected: float) -> None:
    assert word_error_rate(reference, hypothesis) == pytest.approx(expected)


def test_assess_pronunciation_clamps_duration_and_pause_values() -> None:
    metrics = assess_pronunciation("Hello hello um", duration_sec=0.2, pause_sec=5.0)

    assert metrics["speech_rate_wpm"] == 180.0
    assert metrics["pause_ratio"] == 1.0
    assert metrics["filler_count"] == 1
    assert metrics["repetition_count"] == 1
    assert 0 <= metrics["score"] <= 100


def test_assess_pronunciation_ignores_negative_pause_values() -> None:
    metrics = assess_pronunciation("hello world", duration_sec=4.0, pause_sec=-2.0)

    assert metrics["pause_ratio"] == 0.0
    assert metrics["speech_rate_wpm"] == 30.0
    assert 0 <= metrics["score"] <= 100


def test_assess_pronunciation_keeps_silence_low_and_consistent() -> None:
    metrics = assess_pronunciation("", reference_text="please introduce yourself", duration_sec=0.0, pause_sec=3.0)

    assert metrics["speech_rate_wpm"] == 0.0
    assert metrics["pause_ratio"] == 1.0
    assert metrics["filler_count"] == 0
    assert metrics["repetition_count"] == 0
    assert metrics["completeness"] == 0.0
    assert metrics["intelligibility"] == 0.0
    assert metrics["score"] < 40


def test_assess_pronunciation_reference_text_controls_completeness() -> None:
    exact = assess_pronunciation("I can speak clearly", reference_text="I can speak clearly")
    partial = assess_pronunciation("I can speak", reference_text="I can speak clearly")
    without_reference = assess_pronunciation("I can speak")

    assert exact["completeness"] == 1.0
    assert partial["completeness"] == 0.75
    assert without_reference["completeness"] == 1.0
