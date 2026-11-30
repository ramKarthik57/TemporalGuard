from __future__ import annotations
from typing import Mapping, Sequence
from temporalguard.models.namespace import Namespace
from temporalguard.models.pod import Pod
from temporalguard.models.policy import PolicyVersion
from temporalguard.models.flow import Flow


class IndependentSemanticOracle:
    """
    Independent reference semantic oracle for differential testing.
    Uses an independent, direct rule-evaluation logic without shared code paths.
    """

    @classmethod
    def evaluate_oracle_connectivity(
        cls,
        source_policies: Sequence[PolicyVersion],
        dest_policies: Sequence[PolicyVersion],
        flow: Flow,
        source_pod: Pod,
        dest_pod: Pod,
        namespaces: Mapping[str, Namespace],
    ) -> bool:
        # 1. Oracle Egress Check
        src_labels = source_pod.get_labels_dict()
        src_ns = source_pod.namespace
        dest_ns_obj = namespaces.get(dest_pod.namespace)
        dest_ns_labels = dest_ns_obj.get_labels_dict() if dest_ns_obj else {}

        egress_isolating_policies = []
        for pol in source_policies:
            if pol.identity.namespace != src_ns:
                continue
            if "Egress" in pol.policy_types:
                # Direct matchLabels check
                match = True
                for k, v in pol.pod_selector.match_labels:
                    if src_labels.get(k) != v:
                        match = False
                        break
                if match:
                    egress_isolating_policies.append(pol)

        if not egress_isolating_policies:
            egress_decision = True
        else:
            egress_decision = False
            for pol in egress_isolating_policies:
                for rule in pol.egress_rules:
                    # Port match
                    port_ok = False
                    if not rule.ports:
                        port_ok = True
                    else:
                        for p in rule.ports:
                            if p.protocol == flow.protocol and (p.port is None or p.port == flow.destination_port):
                                port_ok = True
                                break
                    if not port_ok:
                        continue

                    # Peer match
                    if not rule.to_peers:
                        egress_decision = True
                        break

                    for peer in rule.to_peers:
                        if peer.is_all_pods:
                            egress_decision = True
                            break
                        pod_ok = True
                        if peer.pod_selector is not None:
                            if peer.namespace_selector is None and dest_pod.namespace != pol.identity.namespace:
                                pod_ok = False
                            else:
                                for k, v in peer.pod_selector.match_labels:
                                    if dest_pod.get_labels_dict().get(k) != v:
                                        pod_ok = False
                                        break
                        ns_ok = True
                        if peer.namespace_selector is not None:
                            for k, v in peer.namespace_selector.match_labels:
                                if dest_ns_labels.get(k) != v:
                                    ns_ok = False
                                    break
                        if pod_ok and ns_ok:
                            egress_decision = True
                            break
                    if egress_decision:
                        break
                if egress_decision:
                    break

        if not egress_decision:
            return False

        # 2. Oracle Ingress Check
        dst_labels = dest_pod.get_labels_dict()
        dst_ns = dest_pod.namespace
        src_ns_obj = namespaces.get(source_pod.namespace)
        src_ns_labels = src_ns_obj.get_labels_dict() if src_ns_obj else {}

        ingress_isolating_policies = []
        for pol in dest_policies:
            if pol.identity.namespace != dst_ns:
                continue
            if "Ingress" in pol.policy_types:
                match = True
                for k, v in pol.pod_selector.match_labels:
                    if dst_labels.get(k) != v:
                        match = False
                        break
                if match:
                    ingress_isolating_policies.append(pol)

        if not ingress_isolating_policies:
            ingress_decision = True
        else:
            ingress_decision = False
            for pol in ingress_isolating_policies:
                for rule in pol.ingress_rules:
                    port_ok = False
                    if not rule.ports:
                        port_ok = True
                    else:
                        for p in rule.ports:
                            if p.protocol == flow.protocol and (p.port is None or p.port == flow.destination_port):
                                port_ok = True
                                break
                    if not port_ok:
                        continue

                    if not rule.from_peers:
                        ingress_decision = True
                        break

                    for peer in rule.from_peers:
                        if peer.is_all_pods:
                            ingress_decision = True
                            break
                        pod_ok = True
                        if peer.pod_selector is not None:
                            if peer.namespace_selector is None and source_pod.namespace != pol.identity.namespace:
                                pod_ok = False
                            else:
                                for k, v in peer.pod_selector.match_labels:
                                    if source_pod.get_labels_dict().get(k) != v:
                                        pod_ok = False
                                        break
                        ns_ok = True
                        if peer.namespace_selector is not None:
                            for k, v in peer.namespace_selector.match_labels:
                                if src_ns_labels.get(k) != v:
                                    ns_ok = False
                                    break
                        if pod_ok and ns_ok:
                            ingress_decision = True
                            break
                    if ingress_decision:
                        break
                if ingress_decision:
                    break

        return ingress_decision
