"""Dashboard: every page loads and every control option runs without an exception (streamlit AppTest, headless).

Needs quick artifacts (`python tasks.py quick`). Uses the quick profile so it is fast and independent of the full experiment.
"""

import sys
from pathlib import Path

import pytest

from canguard.eval.runner import artifacts_dir

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

pytestmark = pytest.mark.skipif(not (artifacts_dir("quick") / "models.joblib").exists(),
                                reason="run `python tasks.py quick` first")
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


def test_results_every_metric_and_view():
    at = _open("results")
    if not at.radio:
        pytest.skip("no docs/results yet")
    for m in ("recall_all", "fa_per_h_normal", "attack_vs_fault_macro_f1", "macro_f1_4class"):
        at.radio[0].set_value(m).run()
        assert not at.exception, m
    at.radio[1].set_value("class_acc_all").run()
    assert not at.exception


def test_run_index_tolerates_empty_and_stray_entries(tmp_path, monkeypatch):
    import ui.data as d

    (tmp_path / "runs").mkdir()
    monkeypatch.setattr(d, "data_dir", lambda p: tmp_path)
    assert "split" in d.run_index.__wrapped__("x").columns
    (tmp_path / "runs" / ".DS_Store").write_text("x")
    assert d.run_index.__wrapped__("x").empty
