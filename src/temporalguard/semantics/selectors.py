from __future__ import annotations
from typing import Mapping
from temporalguard.models.policy import LabelSelector, Operator


def matches_selector(selector: LabelSelector | None, labels: Mapping[str, str]) -> bool:
    """
    Evaluates whether a Kubernetes LabelSelector matches the given entity labels.
    An empty selector matches all candidate entities.
    """
    if selector is None or selector.is_empty:
        return True

    # 1. MatchLabels: exact key-value subset match
    for k, v in selector.match_labels:
        if labels.get(k) != v:
            return False

    # 2. MatchExpressions: set-theoretic requirement evaluation
    for expr in selector.match_expressions:
        key = expr.key
        op = expr.operator
        val = labels.get(key)

        if op == Operator.IN.value:
            if val is None or val not in expr.values:
                return False
        elif op == Operator.NOT_IN.value:
            if val is not None and val in expr.values:
                return False
        elif op == Operator.EXISTS.value:
            if key not in labels:
                return False
        elif op == Operator.DOES_NOT_EXIST.value:
            if key in labels:
                return False
        else:
            raise ValueError(f"Unknown selector operator: {op}")

    return True
