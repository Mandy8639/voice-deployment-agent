"""MCP tests: exactly three tools, server name, draft-only behaviour."""

from __future__ import annotations

import asyncio

import pytest

from voice_deployment import mcp_server
from voice_deployment.mcp_server import conversation_draft, deploy_check, voice_search
from tests.conftest import record


def _case():
    return {
        "id": "EF-TM",
        "category": "clean",
        "request_text": "Order flow",
        "requester_id": "REQ-01",
        "requester_name": "Maya Chen",
        "domain": "support",
        "freshness_target_days": 7,
        "records": [record("RN-SU-01"), record("AP-SU")],
        "notes": [{"text": "Deployment note: RN-SU-01 is current.", "source": "RN-SU-01"}],
        "claims": [{"text": "RN-SU-01 is a governed record.", "source": "RN-SU-01"}],
        "required_evidence": ["RN-SU-01:schema", "RN-SU-01:freshness"],
    }


def test_server_has_exactly_three_tools():
    from fastmcp import Client

    async def _list():
        async with Client(mcp_server.mcp) as client:
            return await client.list_tools()

    tools = asyncio.run(_list())
    names = sorted(tool.name for tool in tools)
    assert names == ["conversation_draft", "deploy_check", "voice_search"]


def test_server_name():
    assert mcp_server.mcp.name == "voice-deployment-agent"


def test_voice_search_tool_returns_governed_matches():
    result = voice_search(_case())
    assert result["case_id"] == "EF-TM"
    assert result["strategy"] == "hybrid"
    assert [m["record_id"] for m in result["matches"]] == ["RN-SU-01"]
    assert result["matches"][0]["source"] == "RN-SU-01"


def test_voice_search_tool_strategy_kwarg():
    result = voice_search(_case(), strategy="keyword")
    assert result["strategy"] == "keyword"
    assert [m["record_id"] for m in result["matches"]] == ["RN-SU-01"]


def test_deploy_check_tool_returns_plan_and_strategies():
    result = deploy_check(_case())
    assert result["approval_id"] == "AP-SU"
    assert result["safe"] is True
    assert result["contraindications"] == []
    assert result["plan"] is not None
    assert result["plan"]["read_only"] is True
    assert set(result["retrieval_strategies"]) == {"keyword", "vector", "hybrid"}


def test_conversation_draft_tool_is_draft_only():
    result = conversation_draft(_case(), "RN-SU-01")
    assert result["status"] == "draft"
    assert result["shared"] is False
    assert result["sent"] is False
    assert result["lead_message"]["sent"] is False
    assert "order status lookup" in result["summary"]
    with pytest.raises(ValueError, match="not a confirmed match"):
        conversation_draft(_case(), "RN-XX-99")
