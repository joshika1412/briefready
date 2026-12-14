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
