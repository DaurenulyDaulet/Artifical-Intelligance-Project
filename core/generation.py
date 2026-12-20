"""Constrain optional model output to synthetic fixture identifiers."""

import json
import os
from urllib.parse import urlsplit

import httpx


def configured():
    url = urlsplit(os.getenv("LAB_ENDPOINT", ""))
    return bool(
        os.getenv("LAB_MODEL")
        and url.hostname
        and (
            url.scheme == "https"
            or (url.scheme == "http" and url.hostname in ("localhost", "127.0.0.1"))
        )
    )


def plan():
    if not configured():
        raise ValueError("Provider disabled")
    headers = {}
    if key := os.getenv("LAB_KEY"):
        headers["Authorization"] = "Bearer " + key
    prompt = (
        "Design negative read checks for two synthetic tenants. Tenant 1 owns document 11, tenant 2 owns 22. "
        "Return only a JSON array of one or two distinct [tenant, own, forbidden] integer triples."
    )
    with (
        httpx.Client(timeout=10, trust_env=False) as client,
        client.stream(
            "POST",
            os.environ["LAB_ENDPOINT"],
            headers=headers,
            json={
                "model": os.environ["LAB_MODEL"],
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 100,
            },
        ) as response,
    ):
        response.raise_for_status()
        body = bytearray()
        for chunk in response.iter_bytes():
            body.extend(chunk)
            if len(body) > 16384:
                raise ValueError
    cases = json.loads(json.loads(body)["choices"][0]["message"]["content"])
    allowed = [[1, 11, 22], [2, 22, 11]]
    if not isinstance(cases, list) or not 1 <= len(cases) <= 2:
        raise ValueError
    if (
        any(row not in allowed or any(type(i) is not int for i in row) for row in cases)
        or cases.count(cases[0]) > 1
    ):
        raise ValueError
    return cases


def regression(cases):
    return f"""from fastapi.testclient import TestClient
from app import app


def test_foreign_document_hidden():
    for tenant, own, forbidden in {cases!r}:
        response = TestClient(app).get("/docs-list", headers={{"X-Tenant": str(tenant)}})
        assert response.status_code == 200
        assert own in response.json()
        assert forbidden not in response.json(), "TENANT_BOUNDARY"
"""
