from __future__ import annotations
from pathlib import Path
from temporalguard.models.counterexample import CounterexampleTrace
from temporalguard.models.state import CanonicalState
from temporalguard.models.transition import Transition


class GraphExporter:
    """Exports state transition graphs and counterexample paths to Graphviz DOT format."""

    @classmethod
    def export_counterexample_dot(cls, trace: CounterexampleTrace, output_path: str | Path) -> str:
        lines = [
            "digraph CounterexampleTrace {",
            '  rankdir="LR";',
            '  node [shape="box", style="rounded", fontname="Helvetica"];',
            '  edge [fontname="Helvetica", fontsize="10"];',
            "",
            '  s0 [label="Initial State", fillcolor="lightblue", style="filled,rounded"];',
        ]

        curr_node = "s0"
        for i, step in enumerate(trace.steps, start=1):
            next_node = f"s{i}"
            label = f"State {i}\\nEgress={step.egress_decision}\\nIngress={step.ingress_decision}"
            color = "salmon" if not step.effective_allowed and i == len(trace.steps) else "lightyellow"
            lines.append(f'  {next_node} [label="{label}", fillcolor="{color}", style="filled,rounded"];')
            act_label = repr(step.action).replace('"', '\\"')
            lines.append(f'  {curr_node} -> {next_node} [label="{act_label}"];')
            curr_node = next_node

        lines.append("}")
        dot_str = "\n".join(lines)

        p = Path(output_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(dot_str)

        return dot_str
