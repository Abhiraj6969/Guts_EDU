"""Unit tests for ToolRegistry validation and deduplication."""

from core.tool_registry import ToolRegistry


def test_tool_registry_validates_and_deduplicates():
    reg = ToolRegistry()
    calls = []
    reg.register("append_notes", lambda args: calls.append(args["content_md"]) or "ok")

    res1 = reg.execute("append_notes", {"content_md": "OSI Layer 2"}, action_id="act-1")
    assert res1["ok"] is True
    assert len(calls) == 1

    # Duplicate action_id should be ignored
    res2 = reg.execute("append_notes", {"content_md": "OSI Layer 2"}, action_id="act-1")
    assert res2["ok"] is True
    assert res2.get("duplicate") is True
    assert len(calls) == 1

    # Invalid args should fail validation
    res3 = reg.execute("append_notes", {"content_md": ""})
    assert res3["ok"] is False
