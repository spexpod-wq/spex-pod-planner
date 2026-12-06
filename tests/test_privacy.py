from spex_pod_planner.catalog import load_catalog
from spex_pod_planner.privacy import classify_reduction, screen_privacy


def test_classify_bands():
    assert classify_reduction(10)[0] == "low"
    assert classify_reduction(26)[0] == "moderate"
    assert classify_reduction(30.6)[0] == "high"


def test_screen_privacy_json_shape():
    model = load_catalog().get("spex-two-max")
    result = screen_privacy(model, ambient_db=45, inside_speech_db=60)
    assert result.estimated_outside_speech_db == 29.4
    assert result.band == "high"
    assert "ISO 23351-1" in result.caveats[1]


def test_privacy_rejects_unrealistic_levels():
    import pytest

    model = load_catalog().get("spex-one-max")
    with pytest.raises(ValueError):
        screen_privacy(model, ambient_db=5)
    with pytest.raises(ValueError):
        screen_privacy(model, inside_speech_db=120)
