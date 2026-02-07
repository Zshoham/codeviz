"""C++ parsing via libclang to extract constructor information."""

import sys

from clang.cindex import Index, CursorKind

from codeviz.model import ConstructorInfo
from codeviz.parsing.initializers import get_class_members, parse_member_initializer_list


def find_constructors(translation_unit, source_file: str) -> list[ConstructorInfo]:
    """Find all constructors defined in the given source file."""
    constructors = []

    def visit(cursor, class_name=None, class_members=None):
        try:
            kind = cursor.kind
        except ValueError:
            return

        if cursor.location.file and cursor.location.file.name != source_file:
            return

        if kind == CursorKind.CLASS_DECL or kind == CursorKind.STRUCT_DECL:
            class_name = cursor.spelling
            class_members = get_class_members(cursor)

        if kind == CursorKind.CONSTRUCTOR:
            if class_members is None:
                class_members = set()

            params = []
            for child in cursor.get_children():
                try:
                    child_kind = child.kind
                except ValueError:
                    continue
                if child_kind == CursorKind.PARM_DECL:
                    params.append(f"{child.type.spelling} {child.spelling}")

            signature = f"{class_name}({', '.join(params)})"
            location = f"{cursor.location.file}:{cursor.location.line}"

            member_inits = parse_member_initializer_list(cursor, class_members)

            constructors.append(
                ConstructorInfo(
                    class_name=class_name,
                    signature=signature,
                    location=location,
                    member_inits=member_inits,
                )
            )

        for child in cursor.get_children():
            visit(child, class_name, class_members)

    visit(translation_unit.cursor)
    return constructors


def parse_file(filepath: str) -> list[ConstructorInfo]:
    """Parse a C++ file and extract constructor information."""
    index = Index.create()
    translation_unit = index.parse(filepath, args=["-x", "c++", "-std=c++17"])

    if translation_unit.diagnostics:
        for diag in translation_unit.diagnostics:
            print(f"Warning: {diag}", file=sys.stderr)

    source_file = translation_unit.spelling
    return find_constructors(translation_unit, source_file)
