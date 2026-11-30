from __future__ import annotations
from typing import Any
import yaml

from temporalguard.planning.models import DeploymentPlan, PlanBatch


def dump_deployment_plan_yaml(plan: DeploymentPlan) -> str:
    """Serialize a DeploymentPlan to a YAML string adhering to temporalguard.io/v1alpha1 schema."""
    data = plan.to_dict()
    return yaml.dump(data, sort_keys=False)


def load_deployment_plan_yaml(yaml_str: str) -> DeploymentPlan:
    """Parse and validate a DeploymentPlan from a YAML string."""
    data = yaml.safe_load(yaml_str)
    if not isinstance(data, dict):
        raise ValueError("DeploymentPlan YAML root must be a mapping.")
    
    api_version = data.get("apiVersion")
    if api_version != "temporalguard.io/v1alpha1":
        raise ValueError(f"Unsupported apiVersion '{api_version}'. Expected 'temporalguard.io/v1alpha1'.")
    
    kind = data.get("kind")
    if kind != "DeploymentPlan":
        raise ValueError(f"Unsupported kind '{kind}'. Expected 'DeploymentPlan'.")
    
    meta = data.get("metadata")
    if not isinstance(meta, dict) or "name" not in meta:
        raise ValueError("DeploymentPlan must contain a metadata object with a 'name' field.")
    
    spec = data.get("spec")
    if not isinstance(spec, dict) or "batches" not in spec:
        raise ValueError("DeploymentPlan must contain a spec object with a 'batches' field.")
    
    plan = DeploymentPlan.from_dict(data)
    
    # Validate plan hash if provided
    declared_hash = meta.get("plan_hash")
    if declared_hash:
        computed_hash = plan.compute_plan_hash()
        if declared_hash != computed_hash:
            raise ValueError(f"Plan integrity hash mismatch! Declared: {declared_hash}, Computed: {computed_hash}")
            
    return plan
