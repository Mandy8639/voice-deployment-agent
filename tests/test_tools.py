"""Tool tests: the three allowlisted tools and their helpers."""

from __future__ import annotations

import pytest

from voice_deployment.packet import case_from_dict
from voice_deployment.tools import (
    ALLOWED_TOOLS,
    conversation_draft,
    deploy_check,
    fitting_records,
    voice_search,
)
from tests.conftest import record


def _case(**overrides):
    base = {
        "id": "EF-TT",
        "category": "clean",
        "request_text": "Order flow",
        "requester_id": "REQ-01",
        "requester_name": "Maya Chen",
        "domain": "support",
        "freshness_target_days": 7,
        "records": [record("RN-SU-01"), record("AP-SU")],
        "notes": [],
        "claims": [],
    }
    base.update(overrides)
    return case_from_dict(base)


def test_allowed_tools_is_exactly_three():
    assert ALLOWED_TOOLS == ("voice_search", "deploy_check", "conversation_draft")


def test_voice_search_returns_the_governed_match():
    matches = voice_search(_case())
    assert [m.record.id for m in matches] == ["RN-SU-01"]
    assert matches[0].strategy == "hybrid"
    assert matches[0].source == "RN-SU-01"


def test_voice_search_excludes_restricted_records():
    case = _case(
        domain="sales",
        requester_id="REQ-01",
        records=[record("RN-SA-05"), record("AP-SA")],
    )
    assert voice_search(case) == []


def test_voice_search_excludes_stale_records():
    case = _case(
        domain="support",
        requester_id="REQ-01",
        requester_name="Maya Chen",
        freshness_target_days=7,
        records=[record("RN-SU-10"), record("AP-SU")],
    )
    assert voice_search(case) == []


def test_voice_search_excludes_other_areas():
    case = _case(records=[record("RN-SA-01"), record("AP-SU")])
    assert voice_search(case) == []


def test_deploy_check_builds_a_read_only_plan():
    check = deploy_check(_case())
    assert check.approval_id == "AP-SU"
    assert check.safe is True
    assert check.contraindications == []
    assert check.plan is not None
    assert check.plan.read_only is True
    assert check.plan.sources == ["RN-SU-01"]
    assert set(check.retrieval_strategies) == {"keyword", "vector", "hybrid"}


def test_deploy_check_contraindication_on_write_request():
    case = _case(request_text="Update the order status lookup.")
    check = deploy_check(case)
    assert check.safe is False
    assert check.plan is None
    assert any("Write operation is contraindicated" in c for c in check.contraindications)


def test_conversation_draft_is_draft_only():
    draft = conversation_draft(_case(), "RN-SU-01")
    assert draft.status == "draft"
    assert draft.shared is False
    assert draft.sent is False
    assert draft.lead_message.sent is False
    assert draft.answer_id == "RN-SU-01"
    with pytest.raises(ValueError, match="not a confirmed match"):
        conversation_draft(_case(), "RN-XX-99")


def test_fitting_records_only_returns_governed():
    fitting = fitting_records("REQ-01", "support", 7)
    assert fitting, "at least one support record should fit REQ-01"
    assert all(r["domain"] == "support" for r in fitting)
    assert all(r["freshness_days"] <= 7 for r in fitting)
    assert all(r["visible_to"] in ("shared", "REQ-01") for r in fitting)
