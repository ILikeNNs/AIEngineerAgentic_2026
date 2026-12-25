"""
Shared test fixtures.

Every project in this repo talks to external services (OpenAI, Google Calendar,
Docker, ChromaDB) and imports heavy SDKs. The tests replace those SDKs with
lightweight stub modules so the suite runs with only `pytest` installed, with no
API keys and no network access.
"""
import importlib
import sys
import types
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent


class _StubPackage(types.ModuleType):
    """Empty parent package created for a dotted stub name (e.g. 'google' for 'google.auth')."""


def _as_module(name, value):
    if not isinstance(value, dict):
        return value  # a module or a MagicMock standing in for one
    module = types.ModuleType(name)
    for attr, attr_value in value.items():
        setattr(module, attr, attr_value)
    return module


@pytest.fixture
def load_module():
    """
    Import a project module against stubbed dependencies.

    Usage: load_module("financial_advisor", "app", {"gradio": MagicMock(), "agents": {...}})

    Stubs may be modules (or MagicMocks) or dicts of attributes. Parent packages of
    dotted stub names are created automatically. Stubs and every repo module imported
    during the test are removed from sys.modules afterwards, so same-named modules
    from different projects (app.py, tools.py) never leak into each other.
    """
    modules_before = set(sys.modules)
    replaced = {}
    installed = set()
    path_before = list(sys.path)

    def _install(name, module):
        if name in sys.modules and name not in replaced:
            replaced[name] = sys.modules[name]
        sys.modules[name] = module
        installed.add(name)

    def _is_repo_module(module):
        module_file = getattr(module, "__file__", None)
        return bool(module_file) and Path(module_file).resolve().is_relative_to(REPO_ROOT)

    def _load(project, module_name, stubs=None, extra_path=None):
        stubs = stubs or {}
        # Shortest names first so parents exist before their children are attached
        for name in sorted(stubs, key=lambda n: n.count(".")):
            parts = name.split(".")
            for i in range(1, len(parts)):
                parent = ".".join(parts[:i])
                if parent not in stubs and not isinstance(sys.modules.get(parent), _StubPackage):
                    _install(parent, _StubPackage(parent))
            module = _as_module(name, stubs[name])
            _install(name, module)
            if len(parts) > 1:
                setattr(sys.modules[".".join(parts[:-1])], parts[-1], module)

        project_dir = REPO_ROOT / project
        sys.path.insert(0, str(project_dir / extra_path) if extra_path else str(project_dir))
        importlib.invalidate_caches()
        return importlib.import_module(module_name)

    yield _load

    sys.path[:] = path_before
    # Drop stubs and this repo's modules; leave stdlib / third-party imports cached
    for name in set(sys.modules) - modules_before:
        if name in installed or _is_repo_module(sys.modules[name]):
            del sys.modules[name]
    for name in installed - set(replaced):
        sys.modules.pop(name, None)
    sys.modules.update(replaced)
