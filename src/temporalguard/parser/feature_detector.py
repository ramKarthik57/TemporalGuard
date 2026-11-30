from __future__ import annotations
from typing import Any


class UnsupportedFeatureError(ValueError):
    """Raised when a manifest uses an unsupported NetworkPolicy or networking feature."""
    pass


class FeatureDetector:
    """Scans parsed manifest structures and detects unsupported features."""

    SUPPORTED_API_VERSIONS = {"networking.k8s.io/v1"}
    SUPPORTED_KINDS = {"NetworkPolicy", "SecurityInvariantSet"}

    @classmethod
    def inspect_document(cls, doc: dict[str, Any]) -> None:
        if not isinstance(doc, dict):
            raise UnsupportedFeatureError(f"Manifest document must be a YAML mapping, got {type(doc)}")

        api_version = doc.get("apiVersion")
        kind = doc.get("kind")

        if api_version not in cls.SUPPORTED_API_VERSIONS and kind != "SecurityInvariantSet":
            raise UnsupportedFeatureError(
                f"Unsupported apiVersion: '{api_version}'. TemporalGuard currently supports: {cls.SUPPORTED_API_VERSIONS}"
            )

        if kind not in cls.SUPPORTED_KINDS:
            raise UnsupportedFeatureError(
                f"Unsupported resource kind: '{kind}'. Supported kinds: {cls.SUPPORTED_KINDS}"
            )

        if kind == "NetworkPolicy":
            cls._inspect_network_policy(doc)

    @classmethod
    def _inspect_network_policy(cls, doc: dict[str, Any]) -> None:
        spec = doc.get("spec", {})
        if not isinstance(spec, dict):
            return

        # Inspect ingress rules
        for rule in spec.get("ingress", []):
            if isinstance(rule, dict):
                cls._inspect_rule(rule)

        # Inspect egress rules
        for rule in spec.get("egress", []):
            if isinstance(rule, dict):
                cls._inspect_rule(rule)

    @classmethod
    def _inspect_rule(cls, rule: dict[str, Any]) -> None:
        # Check ports
        for p in rule.get("ports", []):
            if isinstance(p, dict):
                port_val = p.get("port")
                if isinstance(port_val, str):
                    raise UnsupportedFeatureError(
                        f"Named ports ('{port_val}') are unsupported in current scope. Use explicit numeric ports."
                    )
                if "endPort" in p:
                    raise UnsupportedFeatureError(
                        "Port ranges ('endPort') are unsupported in current scope."
                    )
                protocol = p.get("protocol", "TCP")
                if str(protocol).upper() != "TCP":
                    raise UnsupportedFeatureError(
                        f"Protocol '{protocol}' is unsupported. Only TCP is supported in the current scope."
                    )

        # Check peers
        peers = rule.get("from", []) + rule.get("to", [])
        for peer in peers:
            if isinstance(peer, dict):
                if "ipBlock" in peer:
                    raise UnsupportedFeatureError(
                        "External CIDRs ('ipBlock') are unsupported in the East-West pod-to-pod scope."
                    )
