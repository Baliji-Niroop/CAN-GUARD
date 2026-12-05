"""Every relative markdown link and every repo path mentioned in backticks must exist (keeps docs interlinked)."""

import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MD = [ROOT / p for p in subprocess.check_output(["git", "ls-files", "*.md"], cwd=ROOT, text=True).split()]
MD += [p for p in (ROOT / "docs").rglob("*.md") if p not in MD and "results" not in p.parts]
LINK = re.compile(r"\[[^\]]*\]\(([^)#\s]+)(?:#[^)]*)?\)")
PATH = re.compile(r"`((?:docs|src|scripts|configs|app|tests)/[A-Za-z0-9_./-]+)`")
GENERATED = ("docs/results/",)  # produced by `make eval`; checked separately below


@pytest.mark.parametrize("md", MD, ids=lambda p: str(p.relative_to(ROOT)))
def test_relative_links_resolve(md):
    bad = []
    for target in LINK.findall(md.read_text(encoding="utf-8")):
        if target.startswith(("http://", "https://", "mailto:")):
            continue
        if not (md.parent / target).resolve().exists():
            bad.append(target)
    assert not bad, f"broken links in {md.name}: {bad}"


@pytest.mark.parametrize("md", MD, ids=lambda p: str(p.relative_to(ROOT)))
def test_backticked_repo_paths_exist(md):
    bad = []
    for p in PATH.findall(md.read_text(encoding="utf-8")):
        p = p.rstrip(".,")
        if any(ch in p for ch in "*<>") or p.startswith(GENERATED) or p.endswith("/"):
            continue
        if not (ROOT / p).exists():
            bad.append(p)
    assert not bad, f"missing paths referenced in {md.name}: {bad}"


def test_committed_results_referenced_by_claim_ledger_exist():
    led = (ROOT / "docs/project/CLAIM_LEDGER.md").read_text(encoding="utf-8")
    names = set(re.findall(r"`([a-z0-9_]+\.(?:csv|md))`", led))
    missing = [n for n in names if not any((ROOT / "docs/results").rglob(n))]
    assert not missing, missing
