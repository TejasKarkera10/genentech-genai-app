import asyncio
import json

from app.mcp_server import mcp


def _call(name: str, args: dict) -> list:
    """Call an MCP tool and return its content list.

    FastMCP returns a bare content list for tools with a plain-dict return
    type, but a (content, structured_result) tuple for list-returning tools.
    """
    async def run():
        return await mcp.call_tool(name, args)
    result = asyncio.run(run())
    return result[0] if isinstance(result, tuple) else result


def test_mcp_lists_expected_tools():
    async def run():
        return await mcp.list_tools()
    tools = {t.name for t in asyncio.run(run())}
    assert tools == {"search_trials", "get_trial", "draft_patient_summary"}


def test_mcp_search_trials_returns_structured_records():
    content = _call("search_trials", {"query": "breast cancer"})
    assert content
    record = json.loads(content[0].text)
    assert {"nct_id", "title", "phase"} <= set(record)


def test_mcp_get_trial_round_trips_search_hit():
    content = _call("search_trials", {"query": "lung cancer"})
    nct_id = json.loads(content[0].text)["nct_id"]
    detail_content = _call("get_trial", {"nct_id": nct_id})
    detail = json.loads(detail_content[0].text)
    assert detail["nct_id"] == nct_id
    assert "eligibility" in detail


def test_mcp_draft_patient_summary_returns_summary_fields():
    content = _call("search_trials", {"query": "multiple sclerosis"})
    nct_id = json.loads(content[0].text)["nct_id"]
    summary_content = _call("draft_patient_summary", {"nct_id": nct_id})
    summary = json.loads(summary_content[0].text)
    assert summary["nct_id"] == nct_id
    assert "summary" in summary
