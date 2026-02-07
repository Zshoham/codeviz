"""PlantUML rendering for member initialization dependency graphs."""

from codeviz.model import ConstructorInfo


def _sanitize_id(text: str) -> str:
    """Sanitize a string for use as a PlantUML node ID."""
    return (
        text.replace(":", "_")
        .replace("(", "_")
        .replace(")", "_")
        .replace(",", "_")
        .replace(" ", "_")
    )


def build_plantuml_graph(constructors: list[ConstructorInfo]) -> str:
    """Build a PlantUML diagram from constructor information."""
    lines: list[str] = ["@startuml"]

    for ctor in constructors:
        ctor_id = _sanitize_id(ctor.signature)
        subgraph_label = f"{ctor.signature} ({ctor.location})"
        lines.append(f'    rectangle "{subgraph_label}" as {ctor_id} {{')

        for init in ctor.member_inits:
            node_id = f"{ctor_id}_{init.member_name}"
            label = init.member_name
            if init.init_expression:
                label += f"\\n= {init.init_expression}"
            lines.append(f'        rectangle "{label}" as {node_id}')

        for init in ctor.member_inits:
            target_id = f"{ctor_id}_{init.member_name}"
            for dep in init.dependencies:
                source_id = f"{ctor_id}_{dep}"
                lines.append(f"        {source_id} --> {target_id}")

        lines.append("    }")

    lines.append("@enduml")
    return "\n".join(lines) + "\n"
