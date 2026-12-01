from __future__ import annotations
from typing import Sequence, Mapping, TYPE_CHECKING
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

if TYPE_CHECKING:
    from temporalguard.planning.models import DeploymentPlan, PlanBatch


class ModelM4(TransitionModel):
    """
    Model M4: Synchronized Asynchronous Batch Barrier Model (M4-BARRIER).
    
    Formal semantics:
      - System executes a deployment plan pi = <B_1, SYNC_1, ..., B_m, SYNC_m>.
      - Within batch B_k, operations may be submitted asynchronously, but only from B_k.
      - Datapath endpoints commit events asynchronously in FIFO order.
      - If B_k has synchronize_after=True, transition to next batch B_{k+1} requires:
          1. All operations in B_1 ... B_k submitted.
          2. pending_events == empty (Q_pending = emptyset).
          3. All endpoint views match desired configuration (E_views(p, k) == C_desired(k)).
      - CanonicalState.sync_stage represents current batch index (0-indexed).
    """

    def __init__(
        self,
        initial_policies: Sequence[PolicyVersion],
        operations: Sequence[PolicyOperation],
        pods: Sequence[Pod],
        plan: DeploymentPlan,
    ) -> None:
        self._pods = tuple(pods)
        self._operations = {op.op_id: op for op in operations}
        self._all_operations = tuple(operations)
        self._plan = plan
        self._batches = plan.batches

        self._policy_registry: dict[tuple[PolicyIdentity, str], PolicyVersion] = {}
        for p in initial_policies:
            self._policy_registry[(p.identity, p.version_id)] = p
        for op in operations:
            if op.target_version is not None:
                self._policy_registry[(op.identity, op.target_version.version_id)] = op.target_version

        self._initial_desired = {p.identity: (p.version_id, p.generation) for p in initial_policies}

    @property
    def model_name(self) -> str:
        return "M4_BARRIER"

    @property
    def plan(self) -> DeploymentPlan:
        return self._plan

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
        cur_batch_idx = state.sync_stage

        # Terminal state: finished all batches
        if cur_batch_idx >= len(self._batches):
            return []

        cur_batch = self._batches[cur_batch_idx]

        # 1. API Submission Actions for operations in the CURRENT batch
        for op_id in cur_batch.operation_ids:
            op_bit = 1 << op_id
            if state.completed_ops & op_bit:
                continue

            op = self._operations[op_id]
            # Operational dependency check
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

        # 2. Endpoint Commitment Actions (FIFO per endpoint & policy)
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

        # 3. Synchronization Barrier / Batch Advancement Action
        # Can advance if all operations in the current batch have been submitted
        all_cur_ops_submitted = all(
            bool(state.completed_ops & (1 << op_id))
            for op_id in cur_batch.operation_ids
        )

        if all_cur_ops_submitted:
            if cur_batch.synchronize_after:
                # Barrier clearance requirement:
                # Q_pending must be empty AND endpoint views must match desired
                if len(state.pending_events) == 0:
                    desired_map = state.get_desired_map()
                    all_views_match = True
                    for ep_name, ep_view_pairs in state.endpoint_views:
                        ep_view = dict(ep_view_pairs)
                        if ep_view != desired_map:
                            all_views_match = False
                            break
                    if all_views_match:
                        enabled.append(Action(ActionType.WAIT_SYNC, stage=cur_batch_idx + 1))
            else:
                # Asynchronous chaining: no barrier required
                enabled.append(Action(ActionType.WAIT_SYNC, stage=cur_batch_idx + 1))

        return enabled

    def generate_successors(self, state: CanonicalState, action: Action) -> list[CanonicalState]:
        if action.action_type in (ActionType.SUBMIT_CREATE, ActionType.SUBMIT_REPLACE, ActionType.SUBMIT_DELETE):
            return self._handle_submit_action(state, action)
        elif action.action_type == ActionType.COMMIT_ENDPOINT:
            return self._handle_commit_action(state, action)
        elif action.action_type == ActionType.WAIT_SYNC:
            return self._handle_sync_action(state, action)
        return []

    def _handle_submit_action(self, state: CanonicalState, action: Action) -> list[CanonicalState]:
        op_id = action.op_id
        if op_id is None:
            return []
        op = self._operations[op_id]

        new_completed = state.completed_ops | (1 << op_id)
        new_desired = state.get_desired_map()
        cur_gen = new_desired.get(op.identity, ("None", 0))[1] + 1

        target_ver = op.target_version
        target_ver_id = target_ver.version_id if target_ver else "None"
        new_desired[op.identity] = (target_ver_id, cur_gen)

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

        new_events = tuple(e for e in state.pending_events if e.event_id != evt.event_id)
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

    def _handle_sync_action(self, state: CanonicalState, action: Action) -> list[CanonicalState]:
        next_stage = action.stage if action.stage is not None else state.sync_stage + 1
        succ = CanonicalState.create(
            completed_ops=state.completed_ops,
            desired_versions=state.get_desired_map(),
            endpoint_views={ep: dict(pols) for ep, pols in state.endpoint_views},
            pending_events=state.pending_events,
            sync_stage=next_stage,
        )
        return [succ]

    def is_goal(self, state: CanonicalState) -> bool:
        # All operations in plan must be completed
        all_ops = self._plan.all_operation_ids
        all_ops_mask = sum(1 << op_id for op_id in all_ops)
        all_completed = (state.completed_ops & all_ops_mask) == all_ops_mask
        no_pending = len(state.pending_events) == 0
        final_stage = state.sync_stage >= len(self._batches)
        return all_completed and no_pending and final_stage

    def get_effective_policies(self, state: CanonicalState, endpoint_qualified_name: str) -> list[PolicyVersion]:
        view = state.get_endpoint_view(endpoint_qualified_name)
        active: list[PolicyVersion] = []
        for pol_id, (ver_id, gen) in view.items():
            if ver_id != "None" and (pol_id, ver_id) in self._policy_registry:
                active.append(self._policy_registry[(pol_id, ver_id)])
        return active
