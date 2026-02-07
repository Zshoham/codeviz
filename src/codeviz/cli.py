#!/usr/bin/env python3
"""CLI entry point for codeviz."""

import argparse
import sys
from pathlib import Path

from codeviz.parsing.clang_parser import parse_file
from codeviz.rendering.d2_renderer import build_d2_graph
from codeviz.rendering.graphviz_renderer import build_dependency_graph
from codeviz.rendering.mermaid_renderer import build_mermaid_graph
from codeviz.rendering.plantuml_renderer import build_plantuml_graph


def main():
    parser = argparse.ArgumentParser(
        description="Parse C++ constructors and visualize member initialization dependencies"
    )
    parser.add_argument("header_file", help="C++ header file to parse")
    parser.add_argument(
        "--output",
        "-o",
        default=None,
        help="Output name (default: <stem>_deps)",
    )
    parser.add_argument(
        "--format",
        "-f",
        default="pdf",
        choices=["pdf", "png", "svg", "dot", "mermaid", "d2", "plantuml"],
        help="Output format (default: pdf)",
    )
    args = parser.parse_args()

    filepath = args.header_file
    output_name = args.output or Path(filepath).stem + "_deps"

    print(f"Parsing {filepath}...")
    constructors = parse_file(filepath)

    if not constructors:
        print("No constructors found.")
        sys.exit(0)

    print(f"\nFound {len(constructors)} constructor(s):\n")

    for ctor in constructors:
        print(f"  {ctor.signature}")
        print(f"    Location: {ctor.location}")
        for init in ctor.member_inits:
            deps_str = (
                f" (depends on: {', '.join(init.dependencies)})"
                if init.dependencies
                else ""
            )
            print(f"    - {init.member_name} = {init.init_expression}{deps_str}")
        print()

    if args.format == "d2":
        d2_source = build_d2_graph(constructors)
        d2_path = f"{output_name}.d2"
        with open(d2_path, "w") as f:
            f.write(d2_source)
        print(f"D2 diagram saved to: {d2_path}")
    elif args.format == "plantuml":
        plantuml_source = build_plantuml_graph(constructors)
        plantuml_path = f"{output_name}.puml"
        with open(plantuml_path, "w") as f:
            f.write(plantuml_source)
        print(f"PlantUML diagram saved to: {plantuml_path}")
    elif args.format == "mermaid":
        mermaid_source = build_mermaid_graph(constructors)
        mermaid_path = f"{output_name}.mmd"
        with open(mermaid_path, "w") as f:
            f.write(mermaid_source)
        print(f"Mermaid diagram saved to: {mermaid_path}")
    else:
        dot = build_dependency_graph(constructors)
        if args.format == "dot":
            dot_path = f"{output_name}.dot"
            with open(dot_path, "w") as f:
                f.write(dot.source)
            print(f"DOT source saved to: {dot_path}")
        else:
            output_path = dot.render(output_name, format=args.format, cleanup=True)
            print(f"Dependency graph saved to: {output_path}")
