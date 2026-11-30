from __future__ import annotations
import pytest
from temporalguard.models import (
    CanonicalState,
    PendingEvent,
    PolicyIdentity,
    PolicyVersion,
    LabelSelector,
)


def test_canonical_states_differ_by_pending_event_ids():
    p = PolicyIdentity("default", "p1")
    v = PolicyVersion.create(p, "v1", LabelSelector.create({"app": "web"}), ["Ingress"])

    desired = {p: ("v1", 1)}
    views = {"default/web": {p: ("v1", 1)}}

    evt1 = PendingEvent(event_id=1, op_id=1, endpoint="web", endpoint_namespace="default", policy_identity=p, generation=1, version=v)
    evt2 = PendingEvent(event_id=2, op_id=1, endpoint="web", endpoint_namespace="default", policy_identity=p, generation=1, version=v)

    s1 = CanonicalState.create(completed_ops=0, desired_versions=desired, endpoint_views=views, pending_events=(evt1,))
    s2 = CanonicalState.create(completed_ops=0, desired_versions=desired, endpoint_views=views, pending_events=(evt2,))

    # Although current desired and views match, pending event identities differ -> must NOT be equal!
    assert s1 != s2
    assert hash(s1) != hash(s2)


def test_canonical_states_differ_by_generation():
    p = PolicyIdentity("default", "p1")
    desired1 = {p: ("v1", 1)}
    desired2 = {p: ("v1", 2)}
    views1 = {"default/web": {p: ("v1", 1)}}
    views2 = {"default/web": {p: ("v1", 2)}}

    s1 = CanonicalState.create(completed_ops=1, desired_versions=desired1, endpoint_views=views1, pending_events=())
    s2 = CanonicalState.create(completed_ops=1, desired_versions=desired2, endpoint_views=views2, pending_events=())

    assert s1 != s2
    assert hash(s1) != hash(s2)


def test_canonical_states_differ_by_completed_ops():
    p = PolicyIdentity("default", "p1")
    desired = {p: ("v1", 1)}
    views = {"default/web": {p: ("v1", 1)}}

    s1 = CanonicalState.create(completed_ops=1, desired_versions=desired, endpoint_views=views, pending_events=())
    s2 = CanonicalState.create(completed_ops=2, desired_versions=desired, endpoint_views=views, pending_events=())

    assert s1 != s2
    assert hash(s1) != hash(s2)
