from pathlib import Path

import pytest

from codeviz.model import ConstructorInfo, MemberInit
from codeviz.analysis.deps import extract_dependencies
from codeviz.parsing.clang_parser import parse_file
from codeviz.rendering.graphviz_renderer import build_dependency_graph

EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "examples"


def _deps_map(ctor: ConstructorInfo) -> dict[str, set[str]]:
    return {m.member_name: m.dependencies for m in ctor.member_inits}


def _find_ctor(ctors: list[ConstructorInfo], class_name: str, idx: int = 0) -> ConstructorInfo:
    matches = [c for c in ctors if c.class_name == class_name]
    assert len(matches) > idx, f"Expected at least {idx+1} {class_name} ctor(s), got {len(matches)}"
    return matches[idx]


def _filter_file_ctors(ctors: list[ConstructorInfo], filepath: str) -> list[ConstructorInfo]:
    return [c for c in ctors if filepath in c.location]


# ---------------------------------------------------------------------------
# Unit tests for extract_dependencies
# ---------------------------------------------------------------------------

class TestExtractDependencies:
    def test_matching_members(self):
        result = extract_dependencies("width * height", {"width", "height", "area"})
        assert result == {"width", "height"}

    def test_no_matches(self):
        result = extract_dependencies("a + b", {"x", "y"})
        assert result == set()

    def test_empty_expression(self):
        result = extract_dependencies("", {"x", "y"})
        assert result == set()

    def test_ternary_expression(self):
        result = extract_dependencies(
            "count > 0 ? total / count : 0.0",
            {"count", "total", "values"},
        )
        assert result == {"count", "total"}

    def test_empty_members(self):
        result = extract_dependencies("width * height", set())
        assert result == set()

    def test_substring_not_matched(self):
        result = extract_dependencies("counter + 1", {"count"})
        assert result == set()


# ---------------------------------------------------------------------------
# Integration tests: simple_deps.hpp
# ---------------------------------------------------------------------------

class TestSimpleDeps:
    @pytest.fixture(scope="class")
    def ctors(self):
        filepath = str(EXAMPLES_DIR / "simple_deps.hpp")
        all_ctors = parse_file(filepath)
        return _filter_file_ctors(all_ctors, "simple_deps.hpp")

    def test_finds_two_constructors(self, ctors):
        class_names = {c.class_name for c in ctors}
        assert "Rectangle" in class_names
        assert "UserProfile" in class_names

    def test_rectangle_area_deps(self, ctors):
        deps = _deps_map(_find_ctor(ctors, "Rectangle"))
        assert deps["area"] == {"width", "height"}

    def test_rectangle_diagonal_deps(self, ctors):
        deps = _deps_map(_find_ctor(ctors, "Rectangle"))
        assert deps["diagonal"] == {"width", "height"}

    def test_rectangle_width_no_deps(self, ctors):
        deps = _deps_map(_find_ctor(ctors, "Rectangle"))
        assert deps["width"] == set()

    def test_userprofile_display_name_deps(self, ctors):
        deps = _deps_map(_find_ctor(ctors, "UserProfile"))
        assert deps["display_name"] == {"first_name", "last_name"}

    def test_userprofile_email_domain_deps(self, ctors):
        deps = _deps_map(_find_ctor(ctors, "UserProfile"))
        assert deps["email_domain"] == {"email_address"}


# ---------------------------------------------------------------------------
# Integration tests: chain_deps.hpp
# ---------------------------------------------------------------------------

class TestChainDeps:
    @pytest.fixture(scope="class")
    def ctors(self):
        filepath = str(EXAMPLES_DIR / "chain_deps.hpp")
        all_ctors = parse_file(filepath)
        return _filter_file_ctors(all_ctors, "chain_deps.hpp")

    def test_finds_statistics_and_point3d_and_connection(self, ctors):
        class_names = {c.class_name for c in ctors}
        assert "Statistics" in class_names
        assert "Point3D" in class_names
        assert "Connection" in class_names

    def test_statistics_chain(self, ctors):
        deps = _deps_map(_find_ctor(ctors, "Statistics"))
        assert "count" in deps["average"]
        assert "total" in deps["average"]
        assert deps["scaled"] == {"average"}
        assert "average" in deps["normalized"]
        assert "max_val" in deps["normalized"]

    def test_point3d_no_inter_deps(self, ctors):
        deps = _deps_map(_find_ctor(ctors, "Point3D"))
        for member, member_deps in deps.items():
            assert member_deps == set(), f"Point3D.{member} should have no deps"

    def test_connection_has_two_constructors(self, ctors):
        connection_ctors = [c for c in ctors if c.class_name == "Connection"]
        assert len(connection_ctors) == 2

    def test_connection_first_ctor_deps(self, ctors):
        deps = _deps_map(_find_ctor(ctors, "Connection", idx=0))
        assert deps["endpoint"] == {"host", "port"}
        assert deps["is_secure"] == {"port"}


# ---------------------------------------------------------------------------
# Integration tests: complex_deps.hpp
# ---------------------------------------------------------------------------

class TestComplexDeps:
    @pytest.fixture(scope="class")
    def ctors(self):
        filepath = str(EXAMPLES_DIR / "complex_deps.hpp")
        all_ctors = parse_file(filepath)
        return _filter_file_ctors(all_ctors, "complex_deps.hpp")

    def test_finds_game_character(self, ctors):
        class_names = {c.class_name for c in ctors}
        assert "GameCharacter" in class_names

    def test_strength_depends_on_base(self, ctors):
        deps = _deps_map(_find_ctor(ctors, "GameCharacter"))
        assert "base_strength" in deps["strength"]

    def test_max_health_depends_on_stamina(self, ctors):
        deps = _deps_map(_find_ctor(ctors, "GameCharacter"))
        assert "stamina" in deps["max_health"]

    def test_gear_score_has_deps(self, ctors):
        deps = _deps_map(_find_ctor(ctors, "GameCharacter"))
        assert len(deps["gear_score"]) > 0


# ---------------------------------------------------------------------------
# Integration tests: medium_chain_deps.hpp
# ---------------------------------------------------------------------------

class TestMediumChainDeps:
    @pytest.fixture(scope="class")
    def ctors(self):
        filepath = str(EXAMPLES_DIR / "medium_chain_deps.hpp")
        all_ctors = parse_file(filepath)
        return _filter_file_ctors(all_ctors, "medium_chain_deps.hpp")

    def test_finds_flight_control_system(self, ctors):
        class_names = {c.class_name for c in ctors}
        assert "FlightControlSystem" in class_names

    def test_sysclock_depends_on_bus(self, ctors):
        deps = _deps_map(_find_ctor(ctors, "FlightControlSystem"))
        assert deps["sysClock"] == {"bus"}

    def test_comms_depends_on_bus_and_clock(self, ctors):
        deps = _deps_map(_find_ctor(ctors, "FlightControlSystem"))
        assert deps["comms"] == {"bus", "sysClock"}

    def test_autopilot_depends_on_comms(self, ctors):
        deps = _deps_map(_find_ctor(ctors, "FlightControlSystem"))
        assert "comms" in deps["autopilot"]

    def test_all_members_present(self, ctors):
        ctor = _find_ctor(ctors, "FlightControlSystem")
        names = {m.member_name for m in ctor.member_inits}
        expected = {
            "m_serial", "bus", "sysClock",
            "gps", "gyro", "accel", "pitot", "altimeter",
            "nav", "comms", "autopilot",
        }
        assert names == expected

    def test_sensors_depend_on_sysclock(self, ctors):
        deps = _deps_map(_find_ctor(ctors, "FlightControlSystem"))
        for sensor in ("gps", "gyro", "accel", "pitot", "altimeter"):
            assert deps[sensor] == {"sysClock"}, f"{sensor} should depend on sysClock"

    def test_nav_depends_on_sensors(self, ctors):
        deps = _deps_map(_find_ctor(ctors, "FlightControlSystem"))
        assert deps["nav"] == {"gps", "gyro", "accel"}

    def test_bus_no_deps(self, ctors):
        deps = _deps_map(_find_ctor(ctors, "FlightControlSystem"))
        assert deps["bus"] == set()

    def test_autopilot_depends_on_nav_and_comms(self, ctors):
        deps = _deps_map(_find_ctor(ctors, "FlightControlSystem"))
        assert deps["autopilot"] == {"nav", "comms"}


# ---------------------------------------------------------------------------
# Graph generation tests
# ---------------------------------------------------------------------------

class TestBuildDependencyGraph:
    def test_empty_constructors(self):
        dot = build_dependency_graph([])
        assert "digraph" in dot.source
        assert "->" not in dot.source

    def test_manual_constructor_graph(self):
        ctors = [
            ConstructorInfo(
                class_name="Foo",
                signature="Foo(int a)",
                location="test.hpp:1",
                member_inits=[
                    MemberInit("x", "a", set()),
                    MemberInit("y", "x + 1", {"x"}),
                ],
            )
        ]
        dot = build_dependency_graph(ctors)
        source = dot.source
        assert "x" in source
        assert "y" in source
        assert "->" in source

    def test_graph_from_simple_deps(self):
        filepath = str(EXAMPLES_DIR / "simple_deps.hpp")
        all_ctors = parse_file(filepath)
        ctors = _filter_file_ctors(all_ctors, "simple_deps.hpp")
        dot = build_dependency_graph(ctors)
        assert "subgraph" in dot.source
        assert "Rectangle" in dot.source
