"""Semantic evaluation engine for Kubernetes NetworkPolicies."""

from temporalguard.semantics.selectors import matches_selector
from temporalguard.semantics.policy_rules import policy_applies, peer_matches, port_matches
from temporalguard.semantics.ingress import is_ingress_isolated, ingress_permitted, ingress_allowed
from temporalguard.semantics.egress import is_egress_isolated, egress_permitted, egress_allowed
from temporalguard.semantics.connectivity import (
    evaluate_connectivity,
    extract_invariant_flows,
    evaluate_invariants_for_state,
)
from temporalguard.semantics.oracle import IndependentSemanticOracle

__all__ = [
    "matches_selector",
    "policy_applies",
    "peer_matches",
    "port_matches",
    "is_ingress_isolated",
    "ingress_permitted",
    "ingress_allowed",
    "is_egress_isolated",
    "egress_permitted",
    "egress_allowed",
    "evaluate_connectivity",
    "extract_invariant_flows",
    "evaluate_invariants_for_state",
    "IndependentSemanticOracle",
]
