import pytest
from pydantic import ValidationError

from intentops import actions
from intentops import audit as audit_log
from intentops.remediation import Plan


def test_unknown_action_is_refused():
    with pytest.raises(actions.ActionRefused):
        actions.validate("drop-database", "none")


def test_database_is_never_restarted():
    with pytest.raises(actions.ActionRefused):
        actions.validate("restart-nf", "mongo")


def test_allowed_action_passes():
    actions.validate("restart-nf", "amf")


def test_plan_schema_rejects_invented_actions():
    with pytest.raises(ValidationError):
        Plan.model_validate({"steps": [{"action": "rm -rf /", "nf": "none"}], "reason": "x"})


def test_kill_switch_blocks_every_action(tmp_path, monkeypatch):
    switch = tmp_path / ".killswitch"
    switch.touch()
    monkeypatch.setattr(actions, "KILL_SWITCH", switch)
    monkeypatch.setattr(audit_log, "AUDIT_FILE", tmp_path / "audit.jsonl")
    with pytest.raises(actions.ActionRefused, match="kill switch"):
        actions.execute("restart-nf", "amf", approved_by="test")
    assert "action_refused" in (tmp_path / "audit.jsonl").read_text()
