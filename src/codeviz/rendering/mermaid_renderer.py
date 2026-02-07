"""Mermaid rendering for member initialization dependency graphs."""

from codeviz.model import ConstructorInfo


def _sanitize_id(text: str) -> str:
    """Sanitize a string for use as a Mermaid node ID."""
    return (
        text.replace(":", "_")
        .replace("(", "_")
        .replace(")", "_")
        .replace(",", "_")
        .replace(" ", "_")
    )


def _escape_label(text: str) -> str:
    """Escape a string for use inside a Mermaid node label."""
    return text.replace('"', "#quot;")


def build_mermaid_graph(constructors: list[ConstructorInfo]) -> str:
    """Build a Mermaid flowchart from constructor information."""
    lines: list[str] = ["flowchart TB"]

    for ctor in constructors:
        ctor_id = _sanitize_id(ctor.signature)
        subgraph_label = f"{ctor.signature} ({ctor.location})"
        lines.append(f'    subgraph {ctor_id}["{_escape_label(subgraph_label)}"]')

        for init in ctor.member_inits:
            node_id = f"{ctor_id}_{init.member_name}"
            label = init.member_name
            if init.init_expression:
                label += f"\\n= {init.init_expression}"
            lines.append(f'        {node_id}["{_escape_label(label)}"]')

        for init in ctor.member_inits:
            target_id = f"{ctor_id}_{init.member_name}"
            for dep in init.dependencies:
                source_id = f"{ctor_id}_{dep}"
                lines.append(f"        {source_id} --> {target_id}")

        lines.append("    end")

    return "\n".join(lines) + "\n"
