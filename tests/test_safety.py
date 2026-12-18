import pytest

from intentops import tools
from intentops.agent import run_tool
from intentops.models import Diagnosis


def test_redact_hides_keys():
    assert "8baf473f" not in tools.redact("K=8baf473f2f8fd09487cccbd7097c6862")


def test_logs_reject_unknown_container():
    with pytest.raises(ValueError):
        tools.nf_logs("amf; rm -rf /")


def test_subscriber_rejects_bad_imsi():
    with pytest.raises(ValueError):
        tools.subscriber_exists("1'; db.dropDatabase(); '")


def test_tool_output_is_wrapped_as_untrusted():
    out = run_tool("nf_logs", '{"nf": "evil", "lines": 5}')
    assert out.startswith("<untrusted>") and "tool error" in out


def test_confidence_is_clamped():
    d = Diagnosis(component="amf", category="nf-down", confidence=85, evidence=[], summary="x")
    assert d.confidence == 0.85
