import ast
import difflib
import hashlib
from pathlib import Path

from . import generation
from .runner import run
from .source import inspect_source

DEMO = Path(__file__).resolve().parents[1] / "demo"


def score(results):
    valid = [x for x in results if x in ("KILLED", "SURVIVED")]
    return round(100 * valid.count("KILLED") / len(valid), 2) if valid else None


def regression():
    return """from fastapi.testclient import TestClient
from app import app


def test_foreign_document_hidden():
    response = TestClient(app).get("/docs-list", headers={"X-Tenant": "1"})
    assert response.status_code == 200
    assert 11 in response.json()
    assert 22 not in response.json(), "TENANT_BOUNDARY"
"""


def analyze(opts, cancel, event):
    event("Source analysis")
    src = (DEMO / "app.py").read_text()
    suite = (DEMO / (opts.project + ".py")).read_text()
    row = inspect_source(src, "app.py")[0]
    report = {
        "scope": "Synthetic document reads only",
        "score": None,
        "classification": "INCONCLUSIVE",
        "candidate": row,
        "validated": False,
        "limitations": "One synthetic predicate. Coverage does not establish application security.",
        "recommendation": "Review execution evidence and environment before interpreting results.",
    }
    event("Baseline")
    base = report["baseline"] = run(src, suite, opts, cancel)
    if base["status"] != "PASS":
        return report
    event("Mutation generation")
    original = (
        "select(docs.c.id).where(docs.c.tenant_id == x_tenant).order_by(docs.c.id)"
    )
    modified = "select(docs.c.id).order_by(docs.c.id)"
    if src.count(original) != 1 or row.get("confidence") != "high":
        report["classification"] = "INVALID"
        return report
    variant = src.replace(original, modified)
    ast.parse(variant)
    row.update(
        mutation="Omit demo document scope",
        id=hashlib.sha256(variant.encode()).hexdigest()[:12],
        original=original,
        modified=modified,
    )
    report["diff"] = "".join(
        difflib.unified_diff(
            src.splitlines(True),
            variant.splitlines(True),
            "original/app.py",
            "variant/app.py",
        )
    )
    event("Mutation testing")
    trial = report["trial"] = run(variant, suite, opts, cancel)
    event("Gap detection")
    result = {"PASS": "SURVIVED", "BOUNDARY": "KILLED", "TIMEOUT": "TIMEOUT"}.get(
        trial["status"], "INCONCLUSIVE"
    )
    report.update(classification=result, score=score([result]))
    if result == "KILLED":
        report["recommendation"] = (
            "Maintain negative checks for each new read endpoint."
        )
    if result == "SURVIVED":
        report["recommendation"] = "Assert that tenant 1 cannot read document 22."
        if opts.generate:
            event("Regression generation")
            if opts.mode == "llm":
                try:
                    test = generation.regression(generation.plan())
                except (
                    ValueError,
                    KeyError,
                    TypeError,
                    IndexError,
                    generation.httpx.HTTPError,
                ):
                    report["generation_error"] = (
                        "Provider unavailable or invalid plan. No test validated."
                    )
                    return report
            else:
                test = regression()
            event("Validation · original")
            a = run(src, test, opts, cancel)
            event("Validation · variant")
            b = run(variant, test, opts, cancel)
            report.update(
                generator="LLM-assisted template" if opts.mode == "llm" else "template",
                validation=[a, b],
                validated=a["status"] == "PASS" and b["status"] == "BOUNDARY",
                test=test,
            )
    return report
