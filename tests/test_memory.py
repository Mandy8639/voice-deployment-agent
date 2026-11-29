"""Session-memory tests: notes, dream trigger, consolidation, summary."""

from __future__ import annotations

from voice_deployment.memory import DREAM_TRIGGER_NOTES, SessionMemory


def test_note_and_notes_for():
    memory = SessionMemory()
    entry = memory.note("REQ-01", "What is the order status lookup?", "EF-001", "support")
    assert entry["domain"] == "support"
    assert len(memory.notes_for("REQ-01")) == 1
    assert memory.notes_for("REQ-02") == []


def test_needs_dream_triggers_at_three_notes_in_one_area():
    memory = SessionMemory()
    for i in range(DREAM_TRIGGER_NOTES - 1):
        memory.note("REQ-01", f"Question {i} about order status lookup.", f"EF-00{i}", "support")
    assert memory.needs_dream("REQ-01", "support") is False
    memory.note("REQ-01", "One more question about order status lookup.", "EF-003", "support")
    assert memory.needs_dream("REQ-01", "support") is True
    assert memory.needs_dream("REQ-01", "sales") is False


def test_dream_consolidates_recurring_topics_into_the_wiki():
    memory = SessionMemory()
    memory.note("REQ-01", "What is the order status lookup?", "EF-001", "support")
    memory.note("REQ-01", "How fast is the order status lookup?", "EF-002", "support")
    memory.note("REQ-02", "What is the order status lookup?", "EF-003", "support")
    entries = memory.dream()
    assert entries, "a recurring token should enter the wiki"
    quote = next(e for e in entries if e["topic"] == "order")
    assert quote["note_count"] == 3
    assert quote["domain"] == "support"
    assert memory.wiki_for() == entries


def test_dream_is_idempotent():
    memory = SessionMemory()
    memory.note("REQ-01", "What is the order status lookup?", "EF-001", "support")
    memory.note("REQ-01", "How fast is the order status lookup?", "EF-002", "support")
    first = memory.dream()
    second = memory.dream()
    assert first == second
    assert memory.dreams == 2


def test_summary_counts_only():
    memory = SessionMemory()
    memory.note("REQ-01", "What is the order status lookup?", "EF-001", "support")
    memory.note("REQ-02", "What is the gift card balance check?", "EF-002", "sales")
    summary = memory.summary()
    assert summary == {"requesters": 2, "notes": 2, "wiki_entries": 0, "dreams": 0}
