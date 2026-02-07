"""D2 rendering for member initialization dependency graphs."""

from codeviz.model import ConstructorInfo


def _sanitize_id(text: str) -> str:
    """Sanitize a string for use as a D2 shape ID."""
    return (
        text.replace(":", "_")
        .replace("(", "_")
        .replace(")", "_")
        .replace(",", "_")
        .replace(" ", "_")
    )


def build_d2_graph(constructors: list[ConstructorInfo]) -> str:
    """Build a D2 diagram from constructor information."""
    lines: list[str] = []

    for ctor in constructors:
        ctor_id = _sanitize_id(ctor.signature)
        subgraph_label = f"{ctor.signature} ({ctor.location})"
        lines.append(f"{ctor_id}: {subgraph_label}")

        for init in ctor.member_inits:
            node_id = f"{ctor_id}.{init.member_name}"
            label = init.member_name
            if init.init_expression:
                label += f"\\n= {init.init_expression}"
            lines.append(f"{node_id}: {label}")
            lines.append(f"{node_id}.shape: rectangle")

        for init in ctor.member_inits:
            target_id = f"{ctor_id}.{init.member_name}"
            for dep in init.dependencies:
                source_id = f"{ctor_id}.{dep}"
                lines.append(f"{source_id} -> {target_id}")

    return "\n".join(lines) + "\n"
