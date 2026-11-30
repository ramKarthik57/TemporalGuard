from __future__ import annotations
from typing import Any


class ManifestValidationError(ValueError):
    """Raised when a manifest violates the Kubernetes schema requirements."""
    pass


class SchemaValidator:
    """Validates basic Kubernetes NetworkPolicy manifest schema structure."""

    @classmethod
    def validate_policy_document(cls, doc: dict[str, Any]) -> None:
        if not isinstance(doc, dict):
            raise ManifestValidationError("Document is not a dictionary")

        metadata = doc.get("metadata")
        if not metadata or not isinstance(metadata, dict):
            raise ManifestValidationError("Resource missing 'metadata' mapping")

        name = metadata.get("name")
        if not name or not isinstance(name, str) or not name.strip():
            raise ManifestValidationError("Resource missing valid 'metadata.name'")

        spec = doc.get("spec")
        if spec is None or not isinstance(spec, dict):
            raise ManifestValidationError(f"Policy '{name}' missing 'spec' mapping")

        # Validate podSelector if present
        pod_selector = spec.get("podSelector")
        if pod_selector is not None and not isinstance(pod_selector, dict):
            raise ManifestValidationError(f"Policy '{name}' spec.podSelector must be a mapping")

        # Validate policyTypes if present
        policy_types = spec.get("policyTypes")
        if policy_types is not None:
            if not isinstance(policy_types, list):
                raise ManifestValidationError(f"Policy '{name}' spec.policyTypes must be a list")
            for pt in policy_types:
                if pt not in ("Ingress", "Egress"):
                    raise ManifestValidationError(f"Policy '{name}' invalid policyType: '{pt}'")

        # Validate ingress if present
        ingress = spec.get("ingress")
        if ingress is not None:
            if not isinstance(ingress, list):
                raise ManifestValidationError(f"Policy '{name}' spec.ingress must be a list")
            for i, rule in enumerate(ingress):
                if not isinstance(rule, dict):
                    raise ManifestValidationError(f"Policy '{name}' ingress[{i}] must be a mapping")

        # Validate egress if present
        egress = spec.get("egress")
        if egress is not None:
            if not isinstance(egress, list):
                raise ManifestValidationError(f"Policy '{name}' spec.egress must be a list")
            for i, rule in enumerate(egress):
                if not isinstance(rule, dict):
                    raise ManifestValidationError(f"Policy '{name}' egress[{i}] must be a mapping")
