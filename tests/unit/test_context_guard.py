import pytest
from pathlib import Path
from temporalguard.laboratory.context_guard import ContextGuard, SecurityContextViolation


def test_context_guard_rejects_missing_kubeconfig(tmp_path):
    guard = ContextGuard()
    missing = tmp_path / "missing.kubeconfig"
    with pytest.raises(SecurityContextViolation, match="Kubeconfig path does not exist"):
        guard.validate_command(missing)


def test_context_guard_rejects_unauthorized_context(tmp_path):
    guard = ContextGuard()
    k_file = tmp_path / "lab.kubeconfig"
    k_file.write_text("dummy")
    with pytest.raises(SecurityContextViolation, match="Refusing command against unauthorized context"):
        guard.validate_command(k_file, context="production-cluster")


def test_context_guard_validates_namespace():
    guard = ContextGuard()
    guard.validate_namespace("temporalguard-lab")
    guard.validate_namespace("tg-experiment-s51")
    with pytest.raises(SecurityContextViolation, match="Refusing command in unapproved namespace"):
        guard.validate_namespace("production-database")
