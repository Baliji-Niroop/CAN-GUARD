"""Dashboard: every page loads and every control option runs without an exception (streamlit AppTest, headless).

Needs quick artifacts (`make quick`). Uses the quick profile so it is fast and independent of the full experiment.
"""

import sys
from pathlib import Path

import pytest

from canguard.eval.runner import artifacts_dir

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from ui.content import BENIGN_INFO  # noqa: E402

pytestmark = pytest.mark.skipif(not (artifacts_dir("quick") / "models.joblib").exists(),
                                reason="run `make quick` first")
APP = str(Path(__file__).resolve().parents[1] / "app" / "dashboard.py")


def _open(page: str | None = None):
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(APP, default_timeout=240)
    at.session_state["profile"] = "quick"
    at.run()
    if page:
        at.switch_page(f"pages/{page}.py").run()
    assert not at.exception, at.exception
    return at


def _sb(at, label):
    return next(b for b in at.selectbox if b.label == label)


def _texts(at) -> str:
    parts = [m.value for m in at.markdown] + [c.value for c in at.caption]
    parts += [x.value for x in list(at.info) + list(at.success) + list(at.error) + list(at.warning)]
    return " ".join(str(p) for p in parts)


def test_start_page():
    at = _open()
    t = _texts(at)
    assert "SIMULATED DATA" in t and "The four verdicts" in [s.value for s in at.subheader][1]
    assert len(at.sidebar.selectbox) == 1  # model selector


def test_investigate_every_filter_and_event():
    at = _open("investigate")
    at.radio[0].set_value("all").run()
    assert not at.exception
    for what in ("attack", "fault", "benign", "normal"):
        _sb(at, "What happened in the drive").set_value(what).run()
        assert not at.exception, what
        boxes = [b for b in at.selectbox if b.label == "Event to explain"]
        if boxes:
            for i in range(len(boxes[0].options)):
                boxes[0].set_value(i).run()
                assert not at.exception
                assert "What CAN-Guard saw" in _texts(at)
        boxes = [b for b in at.selectbox if b.label == "Event to explain"]
    ms = at.multiselect[0]
    ms.set_value(["eng_rpm"]).run()
    assert not at.exception


def test_benign_every_effect():
    at = _open("benign")
    for key in BENIGN_INFO:
        at.radio[0].set_value(key).run()
        assert not at.exception, key
        assert any(w in _texts(at) for w in ("No attack alarm", "No events", "called a cyberattack", "did not occur"))


def test_results_every_metric_and_view():
    at = _open("results")
    if not at.radio:
        pytest.skip("no docs/results yet")
    for m in ("recall_all", "fa_per_h_normal", "attack_vs_fault_macro_f1", "benign_attack_rate", "macro_f1_4class"):
        at.radio[0].set_value(m).run()
        assert not at.exception, m
    at.radio[1].set_value("class_acc_all").run()
    assert not at.exception


def test_how_it_works():
    at = _open("how_it_works")
    assert len(at.table) >= 3
    assert "Glossary" in [s.value for s in at.subheader]


def test_live_stream_with_injected_attack():
    at = _open("live")
    at.slider[0].set_value(60).run()                    # drive length
    at.select_slider[0].set_value(20).run()             # playback speed
    _sb(at, "Inject").set_value("constant_offset").run()
    at.button[0].click().run()
    assert not at.exception, at.exception
    t = _texts(at)
    assert "Stream finished" in t
    assert "frames received" in t
