"""Token-level extraction of member initializer lists from C++ constructors."""

from clang.cindex import CursorKind, TokenKind

from codeviz.analysis.deps import extract_dependencies
from codeviz.model import MemberInit


def get_class_members(class_cursor) -> set[str]:
    """Extract all field (member variable) names from a class."""
    members = set()
    for child in class_cursor.get_children():
        try:
            kind = child.kind
        except ValueError:
            continue
        if kind == CursorKind.FIELD_DECL:
            members.add(child.spelling)
    return members


def parse_member_initializer_list(
    ctor_cursor, class_members: set[str]
) -> list[MemberInit]:
    """Parse the member initializer list of a constructor using tokens."""
    tokens = list(ctor_cursor.get_tokens())
    if not tokens:
        return []

    colon_idx = None
    for i, tok in enumerate(tokens):
        if tok.spelling == ":":
            colon_idx = i
            break

    if colon_idx is None:
        return []

    init_tokens = []
    paren_depth = 0
    brace_depth = 0
    prev_spelling = ""
    for tok in tokens[colon_idx + 1 :]:
        if tok.kind == TokenKind.COMMENT:
            init_tokens.append(tok)
            continue

        if tok.spelling == "{" and paren_depth == 0 and brace_depth == 0:
            if prev_spelling not in class_members:
                break
            brace_depth += 1
            init_tokens.append(tok)
            prev_spelling = tok.spelling
            continue

        init_tokens.append(tok)

        if tok.spelling == "(":
            paren_depth += 1
        elif tok.spelling == ")":
            paren_depth -= 1
        elif tok.spelling == "}":
            brace_depth -= 1

        prev_spelling = tok.spelling

    non_comment_tokens = [t for t in init_tokens if t.kind != TokenKind.COMMENT]

    clauses: list[list] = []
    clause: list = []
    paren_depth = 0
    brace_depth = 0
    bracket_depth = 0
    for tok in non_comment_tokens:
        if tok.spelling == "," and paren_depth == 0 and brace_depth == 0 and bracket_depth == 0:
            if clause:
                clauses.append(clause)
                clause = []
            continue

        clause.append(tok)

        if tok.spelling == "(":
            paren_depth += 1
        elif tok.spelling == ")":
            paren_depth -= 1
        elif tok.spelling == "{":
            brace_depth += 1
        elif tok.spelling == "}":
            brace_depth -= 1
        elif tok.spelling == "[":
            bracket_depth += 1
        elif tok.spelling == "]":
            bracket_depth -= 1

    if clause:
        clauses.append(clause)

    inits = []
    for clause in clauses:
        if not clause:
            continue

        name = clause[0].spelling
        if name not in class_members:
            continue

        inner_tokens = []
        if len(clause) > 2:
            open_delim = clause[1].spelling
            if open_delim in ("(", "{"):
                close_delim = ")" if open_delim == "(" else "}"
                depth = 0
                for tok in clause[1:]:
                    if tok.spelling == open_delim:
                        if depth == 0:
                            depth += 1
                            continue
                        depth += 1
                    elif tok.spelling == close_delim:
                        depth -= 1
                        if depth == 0:
                            break
                    inner_tokens.append(tok)

        init_expr = " ".join(t.spelling for t in inner_tokens).strip()
        deps = extract_dependencies(init_expr, class_members - {name})

        inits.append(
            MemberInit(
                member_name=name,
                init_expression=init_expr,
                dependencies=deps,
            )
        )

    return inits
