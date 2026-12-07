from sample_response import SAMPLE

MAX_CHARS = 5000


def review(text):
    # Empty text is an error. app.py catches it and shows a message.
    if not text or not text.strip():
        raise ValueError("Empty request")

    # Cut long text and remember that we did.
    truncated = len(text) > MAX_CHARS
    text = text[:MAX_CHARS]

    # Still the fixed bakery answer. The real code replaces this later.
    result = dict(SAMPLE)
    result["truncated"] = truncated
    return result
