"""Phase 8: headless dashboard smoke test (streamlit AppTest). Needs quick artifacts (`make quick`)."""

from pathlib import Path

import pytest

from canguard.eval.runner import artifacts_dir

pytestmark = pytest.mark.skipif(not (artifacts_dir("quick") / "models.joblib").exists(),
                                reason="run `make quick` first")


def _app():
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app" / "dashboard.py"), default_timeout=180)
    at.run()
    return at


def test_replay_mode_renders_with_banner():
    at = _app()
    assert not at.exception
    assert any("SIMULATED DATA" in e.value for e in at.error)
    assert at.sidebar.radio[0].value == "Replay"


def test_replay_attack_run_shows_verdict():
    at = _app()
    fam = at.sidebar.selectbox[1]
    opts = [o for o in fam.options if "constant_offset" in o]
    if not opts:
        pytest.skip("no constant_offset run in quick profile")
    fam.select(opts[0]).run()
    assert not at.exception
    text = " ".join(m.value for m in at.markdown) + " ".join(i.value for i in at.info)
    assert "confidence" in text


def test_benign_demo_mode_runs():
    at = _app()
    at.sidebar.radio[0].set_value("Benign look-alike demo").run()
    assert not at.exception
    assert any("classified as attack" in (m.value) for m in list(at.success) + list(at.error))
