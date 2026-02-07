"""Dependency analysis for member initializer expressions."""

import re


def extract_dependencies(init_expr: str, class_members: set[str]) -> set[str]:
    """Find which class members are referenced in an initialization expression."""
    deps = set()
    for member in class_members:
        if re.search(rf"\b{re.escape(member)}\b", init_expr):
            deps.add(member)
    return deps
