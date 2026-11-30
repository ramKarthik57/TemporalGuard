from __future__ import annotations
import pytest
from temporalguard.parser import (
    ManifestLoader,
    FeatureDetector,
    UnsupportedFeatureError,
    ManifestValidationError,
)


def test_valid_manifest_parsing():
    yaml_text = """
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: api-allow
  namespace: backend
spec:
  podSelector:
    matchLabels:
      app: api
  ingress:
    - from:
        - podSelector:
            matchLabels:
              app: web
      ports:
        - protocol: TCP
          port: 8080
"""
    policies = ManifestLoader.load_manifest_string(yaml_text)
    assert len(policies) == 1
    pol = policies[0]
    assert pol.identity.qualified_name == "backend/api-allow"
    assert pol.isolates_ingress is True
    assert pol.isolates_egress is False
    assert len(pol.ingress_rules) == 1
    assert pol.ingress_rules[0].ports[0].port == 8080


def test_unsupported_named_port_rejected():
    yaml_text = """
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: named-port-policy
  namespace: default
spec:
  podSelector: {}
  ingress:
    - ports:
        - port: "http"
"""
    with pytest.raises(UnsupportedFeatureError, match="Named ports"):
        ManifestLoader.load_manifest_string(yaml_text)


def test_unsupported_port_range_rejected():
    yaml_text = """
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: range-policy
  namespace: default
spec:
  podSelector: {}
  ingress:
    - ports:
        - port: 8000
          endPort: 8080
"""
    with pytest.raises(UnsupportedFeatureError, match="Port ranges"):
        ManifestLoader.load_manifest_string(yaml_text)


def test_unsupported_ipblock_rejected():
    yaml_text = """
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: ipblock-policy
  namespace: default
spec:
  podSelector: {}
  ingress:
    - from:
        - ipBlock:
            cidr: "10.0.0.0/16"
"""
    with pytest.raises(UnsupportedFeatureError, match="External CIDRs"):
        ManifestLoader.load_manifest_string(yaml_text)


def test_policy_type_defaulting():
    # Only podSelector: defaults to Ingress isolation
    yaml_ingress = """
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-ingress
spec:
  podSelector: {}
"""
    pol_in = ManifestLoader.load_manifest_string(yaml_ingress)[0]
    assert pol_in.policy_types == ("Ingress",)

    # Has egress section: defaults to Ingress and Egress
    yaml_egress = """
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-both
spec:
  podSelector: {}
  egress: []
"""
    pol_both = ManifestLoader.load_manifest_string(yaml_egress)[0]
    assert pol_both.policy_types == ("Egress", "Ingress")
