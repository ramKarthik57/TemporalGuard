from __future__ import annotations
from typing import Sequence, Mapping
from temporalguard.models.pod import Pod
from temporalguard.models.policy import (
    PolicyIdentity,
    PolicyOperation,
    PolicyOperationType,
    PolicyVersion,
)
from temporalguard.models.state import CanonicalState, PendingEvent
from temporalguard.models.transition import Action, ActionType
from temporalguard.transitions.base import TransitionModel


class ModelM2(TransitionModel):
    """
    Model M2: Asynchronous endpoint-view transition model.
    Decouples API operation submission from local endpoint datapath commitment.
    Each endpoint commits in-flight policy updates asynchronously via FIFO PendingEvents.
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

        self._initial_desired = {p.identity: (p.version_id, p.generation) for p in initial_policies}

    @property
    def model_name(self) -> str:
        return "M2_ASYNCHRONOUS"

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

        # 1. API Submission Actions
        for op in self._operations:
            op_bit = 1 << op.op_id
            if state.completed_ops & op_bit:
                continue

            # API submission dependency: dependent operations must be submitted
            if any(not (state.completed_ops & (1 << dep_id)) for dep_id in op.depends_on):
                continue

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

        # 2. Endpoint Commitment Actions (Earliest event per endpoint & policy to preserve FIFO)
        seen_pairs: set[tuple[str, PolicyIdentity]] = set()
        for evt in sorted(state.pending_events, key=lambda x: x.event_id):
            pair = (evt.endpoint_qualified_name, evt.policy_identity)
            if pair not in seen_pairs:
                seen_pairs.add(pair)
                enabled.append(
                    Action(
                        ActionType.COMMIT_ENDPOINT,
                        endpoint=evt.endpoint_qualified_name,
                        policy_identity=evt.policy_identity,
                        event=evt,
                    )
                )

        return enabled

    def generate_successors(self, state: CanonicalState, action: Action) -> list[CanonicalState]:
        if action.action_type in (ActionType.SUBMIT_CREATE, ActionType.SUBMIT_REPLACE, ActionType.SUBMIT_DELETE):
            return self._handle_submit_action(state, action)
        elif action.action_type == ActionType.COMMIT_ENDPOINT:
            return self._handle_commit_action(state, action)
        return []

    def _handle_submit_action(self, state: CanonicalState, action: Action) -> list[CanonicalState]:
        op_id = action.op_id
        if op_id is None:
            return []
        op = next(o for o in self._operations if o.op_id == op_id)

        new_completed = state.completed_ops | (1 << op_id)
        new_desired = state.get_desired_map()
        cur_gen = new_desired.get(op.identity, ("None", 0))[1] + 1

        target_ver = op.target_version
        target_ver_id = target_ver.version_id if target_ver else "None"
        new_desired[op.identity] = (target_ver_id, cur_gen)

        # Enqueue pending events for all endpoints using actual submission sequence for FIFO ordering
        submission_seq = bin(state.completed_ops).count("1") + 1
        new_events = list(state.pending_events)
        for pod_idx, pod in enumerate(self._pods):
            evt_id = submission_seq * 10000 + (pod_idx + 1)
            evt = PendingEvent(
                event_id=evt_id,
                op_id=op_id,
                endpoint=pod.name,
                endpoint_namespace=pod.namespace,
                policy_identity=op.identity,
                generation=cur_gen,
                version=target_ver,
            )
            new_events.append(evt)

        # Endpoint views remain unchanged at API submission time
        succ = CanonicalState.create(
            completed_ops=new_completed,
            desired_versions=new_desired,
            endpoint_views={ep: dict(pols) for ep, pols in state.endpoint_views},
            pending_events=tuple(new_events),
            sync_stage=state.sync_stage,
        )
        return [succ]

    def _handle_commit_action(self, state: CanonicalState, action: Action) -> list[CanonicalState]:
        evt = action.event
        if evt is None:
            return []

        # Remove committed event
        new_events = tuple(e for e in state.pending_events if e.event_id != evt.event_id)

        # Update specific endpoint view
        ep_views = {ep: dict(pols) for ep, pols in state.endpoint_views}
        ep_name = evt.endpoint_qualified_name
        if ep_name not in ep_views:
            ep_views[ep_name] = {}

        ver_id = evt.version.version_id if evt.version else "None"
        ep_views[ep_name][evt.policy_identity] = (ver_id, evt.generation)

        succ = CanonicalState.create(
            completed_ops=state.completed_ops,
            desired_versions=state.get_desired_map(),
            endpoint_views=ep_views,
            pending_events=new_events,
            sync_stage=state.sync_stage,
        )
        return [succ]

    def is_goal(self, state: CanonicalState) -> bool:
        target_mask = sum(1 << op.op_id for op in self._operations)
        all_ops_done = (state.completed_ops & target_mask) == target_mask
        no_pending = len(state.pending_events) == 0
        return all_ops_done and no_pending

    def get_effective_policies(self, state: CanonicalState, endpoint_qualified_name: str) -> list[PolicyVersion]:
        view = state.get_endpoint_view(endpoint_qualified_name)
        active: list[PolicyVersion] = []
        for pol_id, (ver_id, gen) in view.items():
            if ver_id != "None" and (pol_id, ver_id) in self._policy_registry:
                active.append(self._policy_registry[(pol_id, ver_id)])
        return active
