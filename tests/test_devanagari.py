"""Hindi (Devanagari) requests: quotes must still verify, and only as whole words."""
import pytest

from briefready.verify import find_quote

TEXT = "हमें एक मेन्यू और बेकरी की वेबसाइट चाहिए। बजट कम है।"


@pytest.mark.parametrize("quote", [
    "एक मेन्यू", "मेन्यू", "बेकरी की", "वेबसाइट", "चाहिए", "बजट कम है", "कम है",
])
def test_whole_hindi_quotes_verify(quote):
    span = find_quote(TEXT, quote)
    assert span is not None
    assert TEXT[span[0]:span[1]] == quote


@pytest.mark.parametrize("quote", ["बेकर", "मेन्", "वेबसाइ", "बज", "एक मेन्"])
def test_half_words_do_not_verify(quote):
    assert find_quote(TEXT, quote) is None


def test_mixed_hindi_and_english():
    text = "website बनवानी है, budget थोड़ा कम है"
    assert find_quote(text, "थोड़ा कम") is not None
    assert find_quote(text, "budget") is not None
    assert find_quote(text, "budg") is None


def test_english_behaviour_is_unchanged():
    text = "I need a modern website quickly."
    assert find_quote(text, "modern website") is not None
    assert find_quote(text, "moder") is None
    assert find_quote(text, "QUICKLY") is not None
