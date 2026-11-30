from __future__ import annotations
import pytest
from temporalguard.models import (
    Namespace,
    Pod,
    LabelSelector,
    LabelSelectorRequirement,
    NetworkPolicyPort,
    NetworkPolicyPeer,
    PolicyIdentity,
    PolicyVersion,
    Flow,
    CanonicalState,
    PendingEvent,
    SecurityInvariant,
    InvariantType,
)


def test_namespace_immutability_and_hashing():
    ns1 = Namespace.create("prod", {"env": "prod", "tier": "1"})
    ns2 = Namespace.create("prod", {"tier": "1", "env": "prod"})
    assert ns1 == ns2
    assert hash(ns1) == hash(ns2)
    with pytest.raises(Exception):
        ns1.name = "dev"  # type: ignore


def test_pod_immutability():
    p = Pod.create("web-1", "prod", {"app": "web"})
    assert p.qualified_name == "prod/web-1"
    assert p.get_labels_dict() == {"app": "web"}


def test_label_selector_requirements():
    req_in = LabelSelectorRequirement.create("tier", "In", ["backend", "frontend"])
    assert req_in.operator == "In"
    assert req_in.values == ("backend", "frontend")

    req_exists = LabelSelectorRequirement.create("tier", "Exists")
    assert req_exists.values == ()

    with pytest.raises(ValueError):
        LabelSelectorRequirement.create("tier", "In", [])

    with pytest.raises(ValueError):
        LabelSelectorRequirement.create("tier", "Exists", ["invalid"])


def test_port_validation():
    port_tcp = NetworkPolicyPort.create("TCP", 443)
    assert port_tcp.protocol == "TCP"
    assert port_tcp.port == 443
    assert not port_tcp.is_wildcard

    wildcard_port = NetworkPolicyPort.create("TCP", None)
    assert wildcard_port.is_wildcard

    with pytest.raises(ValueError, match="Unsupported protocol"):
        NetworkPolicyPort.create("UDP", 53)

    with pytest.raises(ValueError, match="Port must be between 1 and 65535"):
        NetworkPolicyPort.create("TCP", 70000)


def test_flow_loopback_rejection():
    with pytest.raises(ValueError, match="Loopback"):
        Flow("pod-a", "default", "pod-a", "default", "TCP", 80)
