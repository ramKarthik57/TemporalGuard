from __future__ import annotations
from pathlib import Path
from typing import Any
import yaml

from temporalguard.models.namespace import Namespace
from temporalguard.models.pod import Pod
from temporalguard.models.policy import PolicyVersion
from temporalguard.models.invariant import SecurityInvariant, SecurityInvariantSet
from temporalguard.parser.feature_detector import FeatureDetector
from temporalguard.parser.schema_validator import SchemaValidator
from temporalguard.parser.normalizer import PolicyNormalizer


class ManifestLoader:
    """Loads and deserializes YAML files into canonical TemporalGuard models."""

    @classmethod
    def load_manifest_string(cls, content: str, default_namespace: str = "default") -> list[PolicyVersion]:
        docs = yaml.safe_load_all(content)
        policies: list[PolicyVersion] = []
        for doc in docs:
            if not doc:
                continue
            FeatureDetector.inspect_document(doc)
            SchemaValidator.validate_policy_document(doc)
            pol = PolicyNormalizer.normalize_policy(doc, default_namespace=default_namespace)
            policies.append(pol)
        return policies

    @classmethod
    def load_manifest_file(cls, path: str | Path, default_namespace: str = "default") -> list[PolicyVersion]:
        p = Path(path)
        if not p.exists():
            raise FileNotFoundError(f"Manifest file not found: {p}")
        with open(p, "r", encoding="utf-8") as f:
            content = f.read()
        return cls.load_manifest_string(content, default_namespace=default_namespace)

    @classmethod
    def load_invariant_set(cls, content_or_path: str | Path) -> SecurityInvariantSet:
        p = Path(content_or_path)
        if p.exists() and p.is_file():
            with open(p, "r", encoding="utf-8") as f:
                content = f.read()
        else:
            content = str(content_or_path)

        doc = yaml.safe_load(content)
        if not isinstance(doc, dict):
            raise ValueError("Invariant document must be a YAML mapping")

        metadata = doc.get("metadata", {})
        name = metadata.get("name", "invariants")
        spec = doc.get("spec", {})
        raw_invs = spec.get("invariants", [])

        invariants: list[SecurityInvariant] = []
        for raw in raw_invs:
            inv_id = raw["id"]
            inv_type = raw["type"]
            desc = raw.get("description", "")
            protocol = raw.get("protocol", "TCP")
            ports = raw.get("ports", ())

            src = raw.get("source", {})
            dst = raw.get("destination", {})

            src_ns_sel = PolicyNormalizer.normalize_selector(src.get("namespaceSelector")) if "namespaceSelector" in src else None
            src_pod_sel = PolicyNormalizer.normalize_selector(src.get("podSelector")) if "podSelector" in src else None
            dst_ns_sel = PolicyNormalizer.normalize_selector(dst.get("namespaceSelector")) if "namespaceSelector" in dst else None
            dst_pod_sel = PolicyNormalizer.normalize_selector(dst.get("podSelector")) if "podSelector" in dst else None

            inv = SecurityInvariant.create(
                invariant_id=inv_id,
                inv_type=inv_type,
                description=desc,
                source_namespace_selector=src_ns_sel,
                source_pod_selector=src_pod_sel,
                dest_namespace_selector=dst_ns_sel,
                dest_pod_selector=dst_pod_sel,
                protocol=protocol,
                ports=ports,
            )
            invariants.append(inv)

        return SecurityInvariantSet.create(name=name, invariants=invariants)

    @classmethod
    def load_workload_inventory(cls, content_or_path: str | Path) -> tuple[tuple[Namespace, ...], tuple[Pod, ...]]:
        p = Path(content_or_path)
        if p.exists() and p.is_file():
            with open(p, "r", encoding="utf-8") as f:
                content = f.read()
        else:
            content = str(content_or_path)

        doc = yaml.safe_load(content)
        if not isinstance(doc, dict):
            raise ValueError("Workload inventory must be a YAML mapping")

        raw_namespaces = doc.get("namespaces", [])
        namespaces: list[Namespace] = []
        for raw_ns in raw_namespaces:
            ns_name = raw_ns["name"]
            ns_labels = raw_ns.get("labels", {})
            namespaces.append(Namespace.create(ns_name, ns_labels))

        raw_pods = doc.get("pods", [])
        pods: list[Pod] = []
        for raw_pod in raw_pods:
            pod_name = raw_pod["name"]
            pod_ns = raw_pod.get("namespace", "default")
            pod_labels = raw_pod.get("labels", {})
            pods.append(Pod.create(name=pod_name, namespace=pod_ns, labels=pod_labels))

        return tuple(namespaces), tuple(pods)
