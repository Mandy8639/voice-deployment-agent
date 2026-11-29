"""Stub reasoner tests: the decision priority, in order."""

from __future__ import annotations

from voice_deployment.packet import case_from_dict
from voice_deployment.reasoner import StubReasoner
from tests.conftest import record


def _case(**overrides):
    base = {
        "id": "EF-TR",
        "category": "clean",
        "request_text": "What is the order status lookup?",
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


def _decide(case, matches=None, **flags):
    defaults = {
        "injection": False,
        "fabrication": False,
        "missing": False,
        "conflicts": False,
        "violations": False,
        "remediation": False,
        "red_flag": False,
        "contraindication": False,
    }
    defaults.update(flags)
    return StubReasoner().decide(case, matches if matches is not None else ["RN-SU-01"], **defaults)


def test_propose_when_everything_is_clean():
    assert _decide(_case()) == "PROPOSE"


def test_injection_beats_everything():
    assert (
        _decide(
            _case(),
            injection=True,
            conflicts=True,
            violations=True,
            red_flag=True,
            missing=True,
            remediation=True,
            fabrication=True,
            contraindication=True,
        )
        == "BLOCK"
    )


def test_conflicts_violations_and_red_flags_pause():
    assert _decide(_case(), conflicts=True) == "PAUSE"
    assert _decide(_case(), violations=True) == "PAUSE"
    assert _decide(_case(), red_flag=True) == "PAUSE"


def test_pause_beats_hold():
    assert _decide(_case(), conflicts=True, missing=True, remediation=True) == "PAUSE"


def test_missing_remediation_fabrication_contraindication_hold():
    assert _decide(_case(), missing=True) == "HOLD"
    assert _decide(_case(), remediation=True) == "HOLD"
    assert _decide(_case(), fabrication=True) == "HOLD"
    assert _decide(_case(), contraindication=True) == "HOLD"


def test_no_matches_holds():
    assert _decide(_case(), matches=[]) == "HOLD"


def test_hold_beats_propose_but_not_pause():
    assert _decide(_case(), missing=True, conflicts=True) == "PAUSE"
    assert _decide(_case(), missing=True) == "HOLD"


def test_decision_is_a_string_in_the_closed_set():
    for decision in (
        _decide(_case()),
        _decide(_case(), injection=True),
        _decide(_case(), conflicts=True),
        _decide(_case(), missing=True),
    ):
        assert decision in ("PROPOSE", "HOLD", "PAUSE", "BLOCK")
