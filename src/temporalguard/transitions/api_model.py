from __future__ import annotations
from typing import Sequence, Mapping
from temporalguard.models.pod import Pod
from temporalguard.models.policy import (
    PolicyIdentity,
    PolicyOperation,
    PolicyOperationType,
    PolicyVersion,
)
from temporalguard.models.state import CanonicalState
from temporalguard.models.transition import Action, ActionType
from temporalguard.transitions.base import TransitionModel


class ModelM0(TransitionModel):
    """
    Model M0: Atomic baseline model.
    Initial state transitions in one atomic step directly to target state.
    """

    def __init__(
        self,
        initial_policies: Sequence[PolicyVersion],
        target_policies: Sequence[PolicyVersion],
        pods: Sequence[Pod],
    ) -> None:
        self._pods = tuple(pods)
        self._initial_policies = {p.identity: p for p in initial_policies}
        self._target_policies = {p.identity: p for p in target_policies}
        self._policy_registry: dict[tuple[PolicyIdentity, str], PolicyVersion] = {}
        for p in list(initial_policies) + list(target_policies):
            self._policy_registry[(p.identity, p.version_id)] = p

    @property
    def model_name(self) -> str:
        return "M0_ATOMIC"

    def get_initial_state(self) -> CanonicalState:
        desired = {k: (p.version_id, p.generation) for k, p in self._initial_policies.items()}
        views = {p.qualified_name: dict(desired) for p in self._pods}
        return CanonicalState.create(
            completed_ops=0,
            desired_versions=desired,
            endpoint_views=views,
            pending_events=(),
            sync_stage=0,
        )

    def get_enabled_actions(self, state: CanonicalState) -> list[Action]:
        if state.completed_ops == 0:
            return [Action(action_type=ActionType.SUBMIT_REPLACE, op_id=1)]
        return []

    def generate_successors(self, state: CanonicalState, action: Action) -> list[CanonicalState]:
        if state.completed_ops == 0:
            target_desired = {k: (p.version_id, p.generation) for k, p in self._target_policies.items()}
            target_views = {p.qualified_name: dict(target_desired) for p in self._pods}
            target_state = CanonicalState.create(
                completed_ops=1,
                desired_versions=target_desired,
                endpoint_views=target_views,
                pending_events=(),
                sync_stage=1,
            )
            return [target_state]
        return []

    def is_goal(self, state: CanonicalState) -> bool:
        return state.completed_ops == 1

    def get_effective_policies(self, state: CanonicalState, endpoint_qualified_name: str) -> list[PolicyVersion]:
        view = state.get_endpoint_view(endpoint_qualified_name)
        active: list[PolicyVersion] = []
        for pol_id, (ver_id, gen) in view.items():
            if ver_id != "None" and (pol_id, ver_id) in self._policy_registry:
                active.append(self._policy_registry[(pol_id, ver_id)])
        return active


class ModelM1(TransitionModel):
    """
    Model M1: Sequential API configuration model.
    Operations execute sequentially; each operation is globally and atomically applied
    across all endpoints before the next operation executes.
    """

    def __init__(
        self,
        initial_policies: Sequence[PolicyVersion],
        operations: Sequence[PolicyOperation],
        pods: Sequence[Pod],
    ) -> None:
        self._pods = tuple(pods)
        self._operations = tuple(operations)
        self._policy_registry: dict[tuple[PolicyIdentity, str], PolicyVersion] = {}
        for p in initial_policies:
            self._policy_registry[(p.identity, p.version_id)] = p
        for op in operations:
            if op.target_version is not None:
                self._policy_registry[(op.identity, op.target_version.version_id)] = op.target_version

        # Precompute initial desired map
        self._initial_desired = {p.identity: (p.version_id, p.generation) for p in initial_policies}

    @property
    def model_name(self) -> str:
        return "M1_SEQUENTIAL"

    def get_initial_state(self) -> CanonicalState:
        views = {p.qualified_name: dict(self._initial_desired) for p in self._pods}
        return CanonicalState.create(
            completed_ops=0,
            desired_versions=self._initial_desired,
            endpoint_views=views,
            pending_events=(),
            sync_stage=0,
        )

    def get_enabled_actions(self, state: CanonicalState) -> list[Action]:
        enabled: list[Action] = []
        for op in self._operations:
            op_bit = 1 << op.op_id
            if state.completed_ops & op_bit:
                continue

            # Preconditions: all dependent operations must be completed
            if any(not (state.completed_ops & (1 << dep_id)) for dep_id in op.depends_on):
                continue

            # Check preconditions based on operation type
            desired_map = state.get_desired_map()
            current_ver_info = desired_map.get(op.identity, ("None", 0))
            current_ver_id = current_ver_info[0]

            if op.op_type == PolicyOperationType.CREATE:
                if current_ver_id == "None":
                    enabled.append(Action(ActionType.SUBMIT_CREATE, op_id=op.op_id, policy_identity=op.identity))
            elif op.op_type == PolicyOperationType.REPLACE:
                if current_ver_id != "None":
                    enabled.append(Action(ActionType.SUBMIT_REPLACE, op_id=op.op_id, policy_identity=op.identity))
            elif op.op_type == PolicyOperationType.DELETE:
                if current_ver_id != "None":
                    enabled.append(Action(ActionType.SUBMIT_DELETE, op_id=op.op_id, policy_identity=op.identity))
        return enabled

    def generate_successors(self, state: CanonicalState, action: Action) -> list[CanonicalState]:
        op_id = action.op_id
        if op_id is None:
            return []

        # Find operation
        op = next(o for o in self._operations if o.op_id == op_id)
        new_completed = state.completed_ops | (1 << op_id)

        new_desired = state.get_desired_map()
        cur_gen = new_desired.get(op.identity, ("None", 0))[1]

        if op.op_type == PolicyOperationType.CREATE or op.op_type == PolicyOperationType.REPLACE:
            ver = op.target_version
            if ver is not None:
                new_desired[op.identity] = (ver.version_id, cur_gen + 1)
        elif op.op_type == PolicyOperationType.DELETE:
            new_desired[op.identity] = ("None", cur_gen + 1)

        # In M1, all endpoints synchronously reflect the new desired configuration
        new_views = {p.qualified_name: dict(new_desired) for p in self._pods}

        successor = CanonicalState.create(
            completed_ops=new_completed,
            desired_versions=new_desired,
            endpoint_views=new_views,
            pending_events=(),
            sync_stage=state.sync_stage + 1,
        )
        return [successor]

    def is_goal(self, state: CanonicalState) -> bool:
        # All operations completed
        target_mask = sum(1 << op.op_id for op in self._operations)
        return (state.completed_ops & target_mask) == target_mask

    def get_effective_policies(self, state: CanonicalState, endpoint_qualified_name: str) -> list[PolicyVersion]:
        view = state.get_endpoint_view(endpoint_qualified_name)
        active: list[PolicyVersion] = []
        for pol_id, (ver_id, gen) in view.items():
            if ver_id != "None" and (pol_id, ver_id) in self._policy_registry:
                active.append(self._policy_registry[(pol_id, ver_id)])
        return active
