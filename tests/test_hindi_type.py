"""Hindi requests must be detected as the right project type."""
import pytest

from briefready.pipeline import detect_project_type


@pytest.mark.parametrize("text, expected", [
    ("हमें एक मेन्यू और बेकरी की वेबसाइट चाहिए। बजट कम है।", "website"),
    ("हमें एक वेब साइट चाहिए", "website"),
    ("हमें अपनी बेकरी के लिए एक साइट चाहिए", "website"),
    ("हमें एक ऑनलाइन स्टोर चाहिए", "website"),
    ("मुझे एक मोबाइल ऐप चाहिए", "app"),
    ("मुझे अपनी दुकान के लिए लोगो और पोस्टर चाहिए", "design"),
    ("मुझे ब्लॉग लिखवाना है", "content"),
])
def test_hindi_project_type(text, expected):
    assert detect_project_type(text) == expected


def test_landing_page_copy_is_content_not_website():
    from briefready.pipeline import detect_project_type
    assert detect_project_type("Looking for landing page copy for our B2B tool.") == "content"
    assert detect_project_type("Build a landing page for my bakery.") == "website"


def test_write_a_page_is_content_and_brand_identity_is_design():
    from briefready.pipeline import detect_project_type
    assert detect_project_type("Write a 200-word landing page about our tool.") == "content"
    assert detect_project_type("Need a brand identity for our new cafe website.") == "design"
