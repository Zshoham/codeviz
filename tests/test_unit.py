"""Unit tests that do not depend on the examples/ directory.

These tests exercise core logic via pure-function calls and by writing
small C++ snippets to temporary files parsed through libclang.
"""

import textwrap
import tempfile
from pathlib import Path

import pytest

from codeviz.model import ConstructorInfo, MemberInit
from codeviz.analysis.deps import extract_dependencies
from codeviz.parsing.clang_parser import parse_file
from codeviz.rendering.d2_renderer import build_d2_graph
from codeviz.rendering.graphviz_renderer import build_dependency_graph, _sanitize_id
from codeviz.rendering.plantuml_renderer import build_plantuml_graph


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _write_tmp_hpp(tmp_path: Path, code: str) -> str:
    """Write a C++ snippet into a temp .hpp file and return its path."""
    p = tmp_path / "test.hpp"
    p.write_text(textwrap.dedent(code))
    return str(p)


def _deps_map(ctor: ConstructorInfo) -> dict[str, set[str]]:
    return {m.member_name: m.dependencies for m in ctor.member_inits}


def _find_ctor(ctors: list[ConstructorInfo], class_name: str, idx: int = 0) -> ConstructorInfo:
    matches = [c for c in ctors if c.class_name == class_name]
    assert len(matches) > idx
    return matches[idx]


# ---------------------------------------------------------------------------
# extract_dependencies – additional edge-case coverage
# ---------------------------------------------------------------------------

class TestExtractDependenciesExtra:
    def test_member_appears_twice(self):
        result = extract_dependencies("x + x", {"x", "y"})
        assert result == {"x"}

    def test_member_inside_function_call(self):
        result = extract_dependencies("std::max(a, b)", {"a", "b", "c"})
        assert result == {"a", "b"}

    def test_underscore_member(self):
        result = extract_dependencies("my_var + 1", {"my_var", "my"})
        assert result == {"my_var"}

    def test_numeric_literal_no_match(self):
        result = extract_dependencies("42", {"x"})
        assert result == set()

    def test_single_char_members(self):
        result = extract_dependencies("a + b", {"a", "b"})
        assert result == {"a", "b"}


# ---------------------------------------------------------------------------
# parse_file – inline C++ snippets via tmp_path
# ---------------------------------------------------------------------------

class TestParseInlineCpp:
    def test_simple_class_one_dep(self, tmp_path):
        code = """\
        struct Foo {
            int a;
            int b;
            Foo(int v) : a(v), b(a + 1) {}
        };
        """
        ctors = parse_file(_write_tmp_hpp(tmp_path, code))
        ctor = _find_ctor(ctors, "Foo")
        deps = _deps_map(ctor)
        assert deps["a"] == set()
        assert deps["b"] == {"a"}

    def test_no_member_inits(self, tmp_path):
        code = """\
        struct Empty {
            int x;
            Empty() : x(0) {}
        };
        """
        ctors = parse_file(_write_tmp_hpp(tmp_path, code))
        ctor = _find_ctor(ctors, "Empty")
        deps = _deps_map(ctor)
        assert deps["x"] == set()

    def test_chain_of_three(self, tmp_path):
        code = """\
        struct Chain {
            int a;
            int b;
            int c;
            Chain() : a(1), b(a), c(b) {}
        };
        """
        ctors = parse_file(_write_tmp_hpp(tmp_path, code))
        deps = _deps_map(_find_ctor(ctors, "Chain"))
        assert deps["a"] == set()
        assert deps["b"] == {"a"}
        assert deps["c"] == {"b"}

    def test_multiple_deps(self, tmp_path):
        code = """\
        struct Multi {
            int x;
            int y;
            int z;
            Multi() : x(1), y(2), z(x + y) {}
        };
        """
        ctors = parse_file(_write_tmp_hpp(tmp_path, code))
        deps = _deps_map(_find_ctor(ctors, "Multi"))
        assert deps["z"] == {"x", "y"}

    def test_multiple_constructors(self, tmp_path):
        code = """\
        struct Dual {
            int a;
            int b;
            Dual() : a(0), b(0) {}
            Dual(int v) : a(v), b(a) {}
        };
        """
        ctors = parse_file(_write_tmp_hpp(tmp_path, code))
        duals = [c for c in ctors if c.class_name == "Dual"]
        assert len(duals) == 2

    def test_struct_and_class_found(self, tmp_path):
        code = """\
        struct S {
            int x;
            S() : x(0) {}
        };
        class C {
        public:
            int y;
            C() : y(0) {}
        };
        """
        ctors = parse_file(_write_tmp_hpp(tmp_path, code))
        names = {c.class_name for c in ctors}
        assert "S" in names
        assert "C" in names

    def test_brace_init(self, tmp_path):
        code = """\
        struct Brace {
            int a;
            int b;
            Brace() : a{1}, b{a} {}
        };
        """
        ctors = parse_file(_write_tmp_hpp(tmp_path, code))
        deps = _deps_map(_find_ctor(ctors, "Brace"))
        assert deps["a"] == set()
        assert deps["b"] == {"a"}

    def test_mixed_paren_and_brace_init(self, tmp_path):
        code = """\
        struct Mixed {
            int a;
            int b;
            int c;
            Mixed() : a(1), b{a}, c(b) {}
        };
        """
        ctors = parse_file(_write_tmp_hpp(tmp_path, code))
        deps = _deps_map(_find_ctor(ctors, "Mixed"))
        assert deps["a"] == set()
        assert deps["b"] == {"a"}
        assert deps["c"] == {"b"}

    def test_comment_in_initializer_list(self, tmp_path):
        code = """\
        struct Commented {
            int a;
            int b;
            int c;
            Commented() :
                a(1),
                // b depends on a
                b(a),
                /* c depends on b */
                c(b) {}
        };
        """
        ctors = parse_file(_write_tmp_hpp(tmp_path, code))
        deps = _deps_map(_find_ctor(ctors, "Commented"))
        assert deps["a"] == set()
        assert deps["b"] == {"a"}
        assert deps["c"] == {"b"}

    def test_string_literal_args(self, tmp_path):
        code = """\
        #include <string>
        struct Named {
            std::string label;
            std::string tag;
            Named() : label("hello"), tag("world") {}
        };
        """
        ctors = parse_file(_write_tmp_hpp(tmp_path, code))
        ctor = _find_ctor(ctors, "Named")
        names = {m.member_name for m in ctor.member_inits}
        assert "label" in names
        assert "tag" in names

    def test_empty_default_init(self, tmp_path):
        code = """\
        struct Def {
            int a;
            int b;
            Def() : a(), b(a) {}
        };
        """
        ctors = parse_file(_write_tmp_hpp(tmp_path, code))
        deps = _deps_map(_find_ctor(ctors, "Def"))
        assert deps["a"] == set()
        assert deps["b"] == {"a"}

    def test_many_members_all_found(self, tmp_path):
        code = """\
        struct Big {
            int a; int b; int c; int d; int e;
            int f; int g; int h;
            Big() : a(1), b(a), c(b), d(c), e(d), f(e), g(f), h(g) {}
        };
        """
        ctors = parse_file(_write_tmp_hpp(tmp_path, code))
        ctor = _find_ctor(ctors, "Big")
        names = {m.member_name for m in ctor.member_inits}
        assert names == {"a", "b", "c", "d", "e", "f", "g", "h"}
        deps = _deps_map(ctor)
        assert deps["a"] == set()
        assert deps["h"] == {"g"}

    def test_member_init_with_multiple_args(self, tmp_path):
        code = """\
        struct Multi {
            int x;
            int y;
            int z;
            Multi() : x(1), y(2), z(x + y) {}
        };
        """
        ctors = parse_file(_write_tmp_hpp(tmp_path, code))
        deps = _deps_map(_find_ctor(ctors, "Multi"))
        assert deps["z"] == {"x", "y"}

    def test_no_init_list(self, tmp_path):
        code = """\
        struct NoInit {
            int x;
            NoInit() {}
        };
        """
        ctors = parse_file(_write_tmp_hpp(tmp_path, code))
        ctor = _find_ctor(ctors, "NoInit")
        assert ctor.member_inits == []

    def test_no_constructors(self, tmp_path):
        code = """\
        struct Pod {
            int x;
            int y;
        };
        """
        ctors = parse_file(_write_tmp_hpp(tmp_path, code))
        assert ctors == []

    def test_location_contains_filename(self, tmp_path):
        code = """\
        struct Loc {
            int a;
            Loc() : a(0) {}
        };
        """
        ctors = parse_file(_write_tmp_hpp(tmp_path, code))
        assert "test.hpp" in ctors[0].location

    def test_signature_includes_params(self, tmp_path):
        code = """\
        struct Sig {
            int a;
            Sig(int v, double d) : a(v) {}
        };
        """
        ctors = parse_file(_write_tmp_hpp(tmp_path, code))
        assert "int" in ctors[0].signature
        assert "double" in ctors[0].signature


# ---------------------------------------------------------------------------
# build_dependency_graph – pure data, no files needed
# ---------------------------------------------------------------------------

class TestBuildDependencyGraphUnit:
    def test_single_node_no_edges(self):
        ctors = [
            ConstructorInfo(
                class_name="A",
                signature="A()",
                location="a.hpp:1",
                member_inits=[MemberInit("x", "0", set())],
            )
        ]
        dot = build_dependency_graph(ctors)
        assert "x" in dot.source
        assert "->" not in dot.source

    def test_edges_present(self):
        ctors = [
            ConstructorInfo(
                class_name="B",
                signature="B()",
                location="b.hpp:1",
                member_inits=[
                    MemberInit("a", "1", set()),
                    MemberInit("b", "a", {"a"}),
                ],
            )
        ]
        dot = build_dependency_graph(ctors)
        assert "->" in dot.source

    def test_multiple_ctors_produce_subgraphs(self):
        ctors = [
            ConstructorInfo(
                class_name="X",
                signature="X()",
                location="x.hpp:1",
                member_inits=[MemberInit("m", "0", set())],
            ),
            ConstructorInfo(
                class_name="Y",
                signature="Y()",
                location="y.hpp:1",
                member_inits=[MemberInit("n", "0", set())],
            ),
        ]
        dot = build_dependency_graph(ctors)
        assert dot.source.count("subgraph") == 2

    def test_init_expression_in_label(self):
        ctors = [
            ConstructorInfo(
                class_name="L",
                signature="L()",
                location="l.hpp:1",
                member_inits=[MemberInit("val", "42 + x", {"x"})],
            )
        ]
        dot = build_dependency_graph(ctors)
        assert "42 + x" in dot.source

    def test_diamond_deps(self):
        ctors = [
            ConstructorInfo(
                class_name="D",
                signature="D()",
                location="d.hpp:1",
                member_inits=[
                    MemberInit("a", "1", set()),
                    MemberInit("b", "a", {"a"}),
                    MemberInit("c", "a", {"a"}),
                    MemberInit("d", "b + c", {"b", "c"}),
                ],
            )
        ]
        dot = build_dependency_graph(ctors)
        source = dot.source
        assert source.count("->") == 4


# ---------------------------------------------------------------------------
# _sanitize_id – DOT ID escaping
# ---------------------------------------------------------------------------

class TestSanitizeId:
    def test_colons_replaced(self):
        assert ":" not in _sanitize_id("std::string")

    def test_parens_replaced(self):
        result = _sanitize_id("Foo(int a)")
        assert "(" not in result
        assert ")" not in result

    def test_commas_replaced(self):
        assert "," not in _sanitize_id("Foo(int a, int b)")

    def test_spaces_replaced(self):
        assert " " not in _sanitize_id("Foo(int a)")

    def test_plain_string_unchanged(self):
        assert _sanitize_id("abc_123") == "abc_123"


# ---------------------------------------------------------------------------
# build_dependency_graph – signatures with DOT-special characters
# ---------------------------------------------------------------------------

class TestGraphWithSpecialCharSignatures:
    def test_std_colons_in_signature_renders(self, tmp_path):
        ctors = [
            ConstructorInfo(
                class_name="Foo",
                signature="Foo(std::string name, int v)",
                location="foo.hpp:1",
                member_inits=[
                    MemberInit("name", "std::move(name)", set()),
                    MemberInit("val", "v", set()),
                    MemberInit("derived", "val + 1", {"val"}),
                ],
            )
        ]
        dot = build_dependency_graph(ctors)
        dot.render(str(tmp_path / "out"), format="svg", cleanup=True)

    def test_nested_namespaces_in_signature_renders(self, tmp_path):
        ctors = [
            ConstructorInfo(
                class_name="Bar",
                signature="Bar(a::b::c::Type x)",
                location="bar.hpp:1",
                member_inits=[
                    MemberInit("m", "x", set()),
                ],
            )
        ]
        dot = build_dependency_graph(ctors)
        dot.render(str(tmp_path / "out"), format="svg", cleanup=True)

    def test_label_preserves_original_signature(self):
        sig = "Foo(std::string name)"
        ctors = [
            ConstructorInfo(
                class_name="Foo",
                signature=sig,
                location="foo.hpp:1",
                member_inits=[MemberInit("name", "name", set())],
            )
        ]
        dot = build_dependency_graph(ctors)
        assert sig in dot.source

    def test_node_ids_do_not_contain_colons(self):
        ctors = [
            ConstructorInfo(
                class_name="Foo",
                signature="Foo(std::vector<int> v)",
                location="foo.hpp:1",
                member_inits=[
                    MemberInit("a", "1", set()),
                    MemberInit("b", "a", {"a"}),
                ],
            )
        ]
        dot = build_dependency_graph(ctors)
        for line in dot.source.splitlines():
            stripped = line.strip()
            if stripped.startswith('"') and ("[" in stripped or "->" in stripped):
                node_id = stripped.split('"')[1]
                assert ":" not in node_id, f"Node ID contains colon: {node_id}"


# ---------------------------------------------------------------------------
# build_d2_graph – D2 renderer tests
# ---------------------------------------------------------------------------

class TestBuildD2Graph:
    def test_single_node_no_edges(self):
        ctors = [
            ConstructorInfo(
                class_name="A",
                signature="A()",
                location="a.hpp:1",
                member_inits=[MemberInit("x", "0", set())],
            )
        ]
        output = build_d2_graph(ctors)
        assert "x" in output
        assert "->" not in output

    def test_edges_present(self):
        ctors = [
            ConstructorInfo(
                class_name="B",
                signature="B()",
                location="b.hpp:1",
                member_inits=[
                    MemberInit("a", "1", set()),
                    MemberInit("b", "a", {"a"}),
                ],
            )
        ]
        output = build_d2_graph(ctors)
        assert "->" in output

    def test_multiple_ctors_produce_containers(self):
        ctors = [
            ConstructorInfo(
                class_name="X",
                signature="X()",
                location="x.hpp:1",
                member_inits=[MemberInit("m", "0", set())],
            ),
            ConstructorInfo(
                class_name="Y",
                signature="Y()",
                location="y.hpp:1",
                member_inits=[MemberInit("n", "0", set())],
            ),
        ]
        output = build_d2_graph(ctors)
        assert "X__: X() (x.hpp:1)" in output
        assert "Y__: Y() (y.hpp:1)" in output

    def test_init_expression_in_label(self):
        ctors = [
            ConstructorInfo(
                class_name="L",
                signature="L()",
                location="l.hpp:1",
                member_inits=[MemberInit("val", "42 + x", {"x"})],
            )
        ]
        output = build_d2_graph(ctors)
        assert "42 + x" in output

    def test_diamond_deps(self):
        ctors = [
            ConstructorInfo(
                class_name="D",
                signature="D()",
                location="d.hpp:1",
                member_inits=[
                    MemberInit("a", "1", set()),
                    MemberInit("b", "a", {"a"}),
                    MemberInit("c", "a", {"a"}),
                    MemberInit("d", "b + c", {"b", "c"}),
                ],
            )
        ]
        output = build_d2_graph(ctors)
        assert output.count("->") == 4

    def test_nodes_use_rectangle_shape(self):
        ctors = [
            ConstructorInfo(
                class_name="R",
                signature="R()",
                location="r.hpp:1",
                member_inits=[MemberInit("x", "0", set())],
            )
        ]
        output = build_d2_graph(ctors)
        assert "shape: rectangle" in output

    def test_container_label_includes_signature_and_location(self):
        ctors = [
            ConstructorInfo(
                class_name="Foo",
                signature="Foo(int v)",
                location="foo.hpp:5",
                member_inits=[MemberInit("a", "v", set())],
            )
        ]
        output = build_d2_graph(ctors)
        assert "Foo(int v)" in output
        assert "foo.hpp:5" in output

    def test_nested_node_ids_use_dot_notation(self):
        ctors = [
            ConstructorInfo(
                class_name="N",
                signature="N()",
                location="n.hpp:1",
                member_inits=[MemberInit("x", "0", set())],
            )
        ]
        output = build_d2_graph(ctors)
        assert "N__.x:" in output


# ---------------------------------------------------------------------------
# build_plantuml_graph – PlantUML renderer tests
# ---------------------------------------------------------------------------

class TestBuildPlantUMLGraph:
    def test_startuml_and_enduml(self):
        ctors = [
            ConstructorInfo(
                class_name="A",
                signature="A()",
                location="a.hpp:1",
                member_inits=[MemberInit("x", "0", set())],
            )
        ]
        output = build_plantuml_graph(ctors)
        assert output.startswith("@startuml\n")
        assert "@enduml" in output

    def test_single_node_no_edges(self):
        ctors = [
            ConstructorInfo(
                class_name="A",
                signature="A()",
                location="a.hpp:1",
                member_inits=[MemberInit("x", "0", set())],
            )
        ]
        output = build_plantuml_graph(ctors)
        assert "x" in output
        assert "-->" not in output

    def test_edges_present(self):
        ctors = [
            ConstructorInfo(
                class_name="B",
                signature="B()",
                location="b.hpp:1",
                member_inits=[
                    MemberInit("a", "1", set()),
                    MemberInit("b", "a", {"a"}),
                ],
            )
        ]
        output = build_plantuml_graph(ctors)
        assert "-->" in output

    def test_multiple_ctors_produce_rectangles(self):
        ctors = [
            ConstructorInfo(
                class_name="X",
                signature="X()",
                location="x.hpp:1",
                member_inits=[MemberInit("m", "0", set())],
            ),
            ConstructorInfo(
                class_name="Y",
                signature="Y()",
                location="y.hpp:1",
                member_inits=[MemberInit("n", "0", set())],
            ),
        ]
        output = build_plantuml_graph(ctors)
        assert '"X() (x.hpp:1)"' in output
        assert '"Y() (y.hpp:1)"' in output

    def test_init_expression_in_label(self):
        ctors = [
            ConstructorInfo(
                class_name="L",
                signature="L()",
                location="l.hpp:1",
                member_inits=[MemberInit("val", "42 + x", {"x"})],
            )
        ]
        output = build_plantuml_graph(ctors)
        assert "42 + x" in output

    def test_diamond_deps(self):
        ctors = [
            ConstructorInfo(
                class_name="D",
                signature="D()",
                location="d.hpp:1",
                member_inits=[
                    MemberInit("a", "1", set()),
                    MemberInit("b", "a", {"a"}),
                    MemberInit("c", "a", {"a"}),
                    MemberInit("d", "b + c", {"b", "c"}),
                ],
            )
        ]
        output = build_plantuml_graph(ctors)
        assert output.count("-->") == 4

    def test_container_label_includes_signature_and_location(self):
        ctors = [
            ConstructorInfo(
                class_name="Foo",
                signature="Foo(int v)",
                location="foo.hpp:5",
                member_inits=[MemberInit("a", "v", set())],
            )
        ]
        output = build_plantuml_graph(ctors)
        assert "Foo(int v)" in output
        assert "foo.hpp:5" in output
