from __future__ import annotations
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path


class SecurityContextViolation(Exception):
    """Raised when an operation targets an unverified cluster or unauthorized context."""
    pass


@dataclass(frozen=True, slots=True)
class ContextGuard:
    """
    Enforces laboratory containment boundaries for all Kubernetes operations.
    Validates cluster name, kubeconfig location, and authorized namespaces.
    """
    expected_cluster: str = "temporalguard-lab"
    expected_context: str = "kind-temporalguard-lab"
    allowed_namespaces: tuple[str, ...] = ("temporalguard-lab", "default", "kube-system", "cilium-test")

    def validate_command(self, kubeconfig_path: Path | str, context: str | None = None) -> None:
        p = Path(kubeconfig_path).resolve()
        if not p.exists():
            raise SecurityContextViolation(f"Kubeconfig path does not exist: {p}")
        
        ctx = context or self.expected_context
        if ctx != self.expected_context:
            raise SecurityContextViolation(f"Refusing command against unauthorized context '{ctx}'. Expected '{self.expected_context}'.")

    def validate_namespace(self, namespace: str) -> None:
        if namespace not in self.allowed_namespaces and not namespace.startswith("tg-"):
            raise SecurityContextViolation(f"Refusing command in unapproved namespace '{namespace}'.")
