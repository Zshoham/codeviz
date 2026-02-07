"""Graphviz rendering for member initialization dependency graphs."""

import graphviz

from codeviz.model import ConstructorInfo


def _sanitize_id(text: str) -> str:
    """Sanitize a string for use as a DOT node/subgraph ID."""
    return text.replace(":", "_").replace("(", "_").replace(")", "_").replace(",", "_").replace(" ", "_")


def build_dependency_graph(constructors: list[ConstructorInfo]) -> graphviz.Digraph:
    """Build a graphviz dependency graph from constructor information."""
    dot = graphviz.Digraph(comment="Member Initialization Dependencies")
    dot.attr(rankdir="TB", nodesep="0.8", ranksep="1.0", pad="0.5")
    dot.attr("node", margin="0.2,0.1")
    dot.attr("edge", minlen="1.5")

    for ctor in constructors:
        ctor_id = _sanitize_id(ctor.signature)
        with dot.subgraph(name=f"cluster_{ctor_id}") as sub:
            sub.attr(label=f"{ctor.signature}\n({ctor.location})", style="rounded")

            for init in ctor.member_inits:
                node_id = f"{ctor_id}_{init.member_name}"
                label = f"{init.member_name}"
                if init.init_expression:
                    label += f"\n= {init.init_expression}"
                sub.node(node_id, label, shape="box")

            for init in ctor.member_inits:
                target_id = f"{ctor_id}_{init.member_name}"
                for dep in init.dependencies:
                    source_id = f"{ctor_id}_{dep}"
                    sub.edge(source_id, target_id)

    return dot
