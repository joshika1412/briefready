from briefready import pipeline, styles

TEXT = "We want a modern website for our studio."


def _result():
    return pipeline.review(TEXT, use_ai=False)


def test_styles_load_and_have_swatches():
    loaded = styles.load_styles()
    assert len(loaded) >= 8
    assert "<div" in styles.swatch_html(loaded[0])


def test_modern_gets_a_picker_and_suggestions():
    r = _result()
    pending = styles.pending_style_items(r)
    assert pending and pending[0]["quote"].lower() == "modern"
    match, rest = styles.suggest(pending[0], styles.load_styles())
    assert "modern-bold" in [s["id"] for s in match]
    assert len(match) + len(rest) == len(styles.load_styles())


def test_non_style_words_get_no_picker():
    r = pipeline.review("Please finish it ASAP.", use_ai=False)
    assert styles.pending_style_items(r) == []


def test_choosing_a_style_puts_it_in_the_brief():
    r = _result()
    item = styles.pending_style_items(r)[0]
    new = styles.apply_style(r, item["id"], "modern-bold")
    picked = next(i for i in new["items"] if i["id"] == item["id"])
    assert picked["label"] == "chosen by the client"
    assert picked["verificationStatus"] == "chosen by the client"
    assert "Modern Bold" in new["briefText"]
    assert "Style: visual style:" not in new["briefText"]
    assert "(chosen by the client)." in new["briefText"]
    assert ".." not in new["briefText"]
    assert not any(q["text"] == item["question"] for q in new["questions"])
    assert styles.pending_style_items(new) == []
    # the original result is untouched
    assert "Style: To be confirmed." in r["briefText"]


def test_skipping_leaves_style_to_be_confirmed():
    r = _result()
    item = styles.pending_style_items(r)[0]
    new = styles.skip_style(r, item["id"])
    assert styles.pending_style_items(new) == []
    assert any(i["label"] == "Unclear" and i["id"] == item["id"] for i in new["items"])
    assert "Style: To be confirmed." in new["briefText"]


def test_unknown_style_id_does_not_crash():
    r = _result()
    item = styles.pending_style_items(r)[0]
    new = styles.apply_style(r, item["id"], "nope")
    assert "briefText" in new