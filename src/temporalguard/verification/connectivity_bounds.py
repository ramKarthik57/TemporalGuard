from __future__ import annotations
from typing import Sequence, Mapping
from itertools import product
from temporalguard.models.pod import Pod
from temporalguard.models.namespace import Namespace
from temporalguard.models.policy import PolicyVersion
from temporalguard.models.flow import Flow
from temporalguard.semantics.policy_rules import policy_applies, peer_matches, port_matches


class DirectionalConnectivityBounds:
    """
    Isolated implementation of conservative connectivity envelope bounds.
    Supports TG-ENV-BASIC and TG-ENV-JOINT (Theorems J1-J3).
    """

    @classmethod
    def evaluate_local_predicates(
        cls,
        pol: PolicyVersion | None,
        flow: Flow,
        pod: Pod,
        peer_pod: Pod,
        direction: str,
        namespaces: Mapping[str, Namespace],
    ) -> tuple[bool, bool, bool]:
        """
        Returns: (Select, Permit, Block)
        Where Block = Select AND NOT Permit.
        If pol is None (absent): (False, False, False).
        """
        if pol is None:
            return False, False, False

        # Select check
        if not policy_applies(pol, pod, direction):
            return False, False, False
        sel = True

        # Permit check
        rules = pol.ingress_rules if direction == "Ingress" else pol.egress_rules
        permit = False
        for r in rules:
            if r.ports:
                if not any(port_matches(p, flow.destination_port, flow.protocol) for p in r.ports):
                    continue
            peers = r.from_peers if direction == "Ingress" else r.to_peers
            if not peers:
                permit = True
                break
            if any(peer_matches(p, peer_pod, pol.identity.namespace, namespaces) for p in peers):
                permit = True
                break

        block = sel and not permit
        return sel, permit, block

    @classmethod
    def compute_basic_bounds(
        cls,
        version_domains: Sequence[Sequence[PolicyVersion | None]],  # per-policy domain
        flow: Flow,
        pod: Pod,
        peer_pod: Pod,
        direction: str,
        namespaces: Mapping[str, Namespace],
    ) -> tuple[bool, bool]:
        """
        TG-ENV-BASIC bounds:
        BasicLower = NOT MaySelect OR MustPermit
        BasicUpper = NOT MustSelect OR MayPermit
        """
        may_select = False
        must_select = False
        may_permit = False
        must_permit = False

        for dom in version_domains:
            # Check domain
            dom_selects = []
            dom_permits = []
            for ver in dom:
                s, p, _ = cls.evaluate_local_predicates(ver, flow, pod, peer_pod, direction, namespaces)
                dom_selects.append(s)
                dom_permits.append(p)

            if any(dom_selects):
                may_select = True
            if all(dom_selects):
                must_select = True
            if any(dom_permits):
                may_permit = True
            if all(dom_permits):
                must_permit = True

        basic_lower = (not may_select) or must_permit
        basic_upper = (not must_select) or may_permit
        return basic_lower, basic_upper

    @classmethod
    def compute_joint_bounds(
        cls,
        version_domains: Sequence[Sequence[PolicyVersion | None]],
        flow: Flow,
        pod: Pod,
        peer_pod: Pod,
        direction: str,
        namespaces: Mapping[str, Namespace],
    ) -> tuple[bool, bool]:
        """
        TG-ENV-JOINT bounds (Theorems J1-J3):
        JointLower = MustPermit OR NOT MayBlock
        JointUpper = NOT MustSelect OR MayPermit
        """
        may_block = False
        must_permit = False
        must_select = False
        may_permit = False

        for dom in version_domains:
            dom_selects = []
            dom_permits = []
            dom_blocks = []
            for ver in dom:
                s, p, b = cls.evaluate_local_predicates(ver, flow, pod, peer_pod, direction, namespaces)
                dom_selects.append(s)
                dom_permits.append(p)
                dom_blocks.append(b)

            if any(dom_blocks):
                may_block = True
            if all(dom_permits):
                must_permit = True
            if all(dom_selects):
                must_select = True
            if any(dom_permits):
                may_permit = True

        joint_lower = must_permit or (not may_block)
        joint_upper = (not must_select) or may_permit
        return joint_lower, joint_upper

    @classmethod
    def enumerate_product_oracle(
        cls,
        version_domains: Sequence[Sequence[PolicyVersion | None]],
        flow: Flow,
        pod: Pod,
        peer_pod: Pod,
        direction: str,
        namespaces: Mapping[str, Namespace],
    ) -> tuple[bool, bool]:
        """
        Independent exact oracle:
        Enumerates all Cartesian product configurations in prod(version_domains).
        Returns: (UniversalAllowed, ExistentialAllowed).
        """
        decisions: list[bool] = []

        for conf in product(*version_domains):
            # Evaluate configuration
            any_select = False
            any_permit = False
            for ver in conf:
                if ver is None:
                    continue
                s, p, _ = cls.evaluate_local_predicates(ver, flow, pod, peer_pod, direction, namespaces)
                if s:
                    any_select = True
                if p:
                    any_permit = True

            # DirectionAllowed = NOT any_select OR any_permit
            allowed = (not any_select) or any_permit
            decisions.append(allowed)

        universal_allowed = all(decisions)
        existential_allowed = any(decisions)
        return universal_allowed, existential_allowed
