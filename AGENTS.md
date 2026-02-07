# AGENTS.md – codeviz

## Commands
- **Run all tests:** `pixi run test` (runs `pytest -q`)
- **Run single test:** `pixi run pytest tests/test_unit.py::TestParseInlineCpp::test_simple_class_one_dep`
- **Install deps:** `pixi install`
- **CLI:** `pixi run codeviz <header_file> [-o output] [-f pdf|png|svg|dot]`

## Architecture
Python tool that parses C++ constructors via libclang and visualizes member initialization dependencies using Graphviz. Source layout (`src/codeviz/`):
- **model.py** – Dataclasses: `ConstructorInfo`, `MemberInit`
- **parsing/** – `clang_parser.py` (libclang AST traversal), `initializers.py` (member init list extraction)
- **analysis/deps.py** – Regex-based dependency extraction between members
- **rendering/graphviz_renderer.py** – Builds Graphviz DOT digraphs with subgraphs per constructor
- **cli.py** – Argparse entry point (`codeviz` console script)
- **tests/** – pytest; `test_unit.py` (inline C++ snippets via `tmp_path`), `test_member_init_graph.py` (integration with `examples/`)
- **examples/** – Sample `.hpp` files for integration tests

## Code Style
- Python ≥3.10; use modern type hints (`set[str]`, `list[X]`), dataclasses, `pathlib.Path`
- Absolute imports from `codeviz.*`; stdlib first, then third-party, then local
- Tests use pytest with `tmp_path` fixture; group related tests in classes
- No comments unless complex logic; docstrings on modules and public functions
