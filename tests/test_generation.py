import ast
import json

import httpx
import pytest

from core import generation


@pytest.mark.parametrize(
    "content", ["[[2,22,11]]", "[[1,11,11]]", "bad", "[[true,11,22]]"]
)
def test_provider_contract(content, monkeypatch):
    monkeypatch.setenv("LAB_ENDPOINT", "https://example.invalid/chat/completions")
    monkeypatch.setenv("LAB_MODEL", "unit-test")
    client = httpx.Client

    def reply(req):
        assert b"app.py" not in req.content
        return httpx.Response(
            200, json={"choices": [{"message": {"content": content}}]}
        )

    monkeypatch.setattr(
        httpx,
        "Client",
        lambda **opts: client(transport=httpx.MockTransport(reply), **opts),
    )
    if content == "[[2,22,11]]":
        cases = generation.plan()
        assert cases == json.loads(content)
        ast.parse(generation.regression(cases))
    else:
        with pytest.raises(ValueError):
            generation.plan()
