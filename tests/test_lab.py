import io
import stat
import threading
import zipfile

import pytest

from core import pipeline
from core.source import inspect_source, inventory
from main import Options


@pytest.mark.parametrize(
    "name",
    ["../file.py", "/file.py", "C:/test.py", "x/../../bad.py", "link.py", "big.py"],
)
def test_archive_rejection(name):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        entry = zipfile.ZipInfo(name)
        if name == "link.py":
            entry.external_attr = stat.S_IFLNK << 16
        z.writestr(entry, b"x" * (200001 if name == "big.py" else 1))
    with pytest.raises(ValueError):
        inventory(b.getvalue())


def test_chain():
    src = "def f(): return select(D).filter(D.active, D.tenant_id == tid).where(D.tenant_id != other)"
    assert sorted(x["confidence"] for x in inspect_source(src, "demo.py")) == [
        "high",
        "unsupported",
    ]


def test_denominator():
    assert pipeline.score(["TIMEOUT", "INVALID"]) is None
    assert pipeline.score(["KILLED", "SURVIVED", "INCONCLUSIVE"]) == 50


@pytest.mark.parametrize(
    "statuses,expected,valid",
    [
        (["INCONCLUSIVE"], None, False),
        (["PASS", "TIMEOUT"], None, False),
        (["PASS", "BOUNDARY"], 100, False),
        (["PASS", "PASS", "PASS", "INCONCLUSIVE"], 0, False),
        (["PASS", "PASS", "PASS", "BOUNDARY"], 0, True),
    ],
)
def test_decision(monkeypatch, statuses, expected, valid):
    monkeypatch.setattr(pipeline, "run", lambda *args: {"status": statuses.pop(0)})
    report = pipeline.analyze(
        Options(project="weak"), threading.Event(), lambda s: None
    )
    assert report["score"] == expected and report["validated"] is valid
    assert not statuses
