import orjson


def test_langgraph_uses_the_stdlib_backed_safe_orjson_shim() -> None:
    assert orjson.__resolveops_safe_shim__ is True
    payload = ["untrusted text", 42, {"enabled": False}]
    assert orjson.loads(orjson.dumps(payload)) == payload
