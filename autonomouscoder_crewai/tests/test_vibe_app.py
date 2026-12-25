import json
import re
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

PROJECT = "autonomouscoder_crewai"
CONFIG_DIR = Path(__file__).resolve().parents[1] / "src" / "vibe_app" / "config"


def _identity(obj=None, *args, **kwargs):
    return obj


def _crewai_stubs():
    return {
        "crewai": {"Agent": MagicMock(), "Crew": MagicMock(), "Process": MagicMock(), "Task": MagicMock()},
        "crewai.project": {"CrewBase": _identity, "agent": _identity, "crew": _identity, "task": _identity},
        "crewai.agents.agent_builder.base_agent": {"BaseAgent": object},
        # Real @tool("Name") wraps the function in a Tool object; keep it a plain callable here
        "crewai.tools": {"tool": lambda name: (lambda func: func)},
    }


# ======================= sandbox_tools.py =======================

@pytest.fixture
def sandbox(load_module, tmp_path, monkeypatch):
    module = load_module(PROJECT, "vibe_app.tools.sandbox_tools", _crewai_stubs(), extra_path="src")
    sandbox_dir = tmp_path / "sandbox"
    sandbox_dir.mkdir()
    monkeypatch.setattr(module, "SANDBOX_DIR", sandbox_dir)
    return module


ESCAPING_NAMES = [
    "../outside.txt",
    "sub/../../outside.txt",
    ".",
    "",
]


def test_write_then_read_roundtrip(sandbox):
    assert sandbox.write_sandbox_file("backend.py", "print('hi')") == "Wrote 11 characters to backend.py."
    assert sandbox.read_sandbox_file("backend.py") == "print('hi')"


def test_read_missing_file(sandbox):
    assert sandbox.read_sandbox_file("nope.py") == "No such file in the sandbox: nope.py"


def test_list_files(sandbox):
    assert sandbox.list_sandbox_files() == "The sandbox is empty."
    sandbox.write_sandbox_file("b.py", "")
    sandbox.write_sandbox_file("a.py", "")
    assert sandbox.list_sandbox_files() == "a.py\nb.py"


@pytest.mark.parametrize("filename", ESCAPING_NAMES)
def test_write_cannot_escape_sandbox(sandbox, filename):
    result = sandbox.write_sandbox_file(filename, "pwned")
    assert result.startswith("Invalid filename")
    assert not (sandbox.SANDBOX_DIR.parent / "outside.txt").exists()


def test_write_rejects_absolute_path_outside_sandbox(sandbox):
    target = sandbox.SANDBOX_DIR.parent / "outside.txt"
    assert sandbox.write_sandbox_file(str(target), "pwned").startswith("Invalid filename")
    assert not target.exists()


@pytest.mark.parametrize("filename", ESCAPING_NAMES)
def test_read_cannot_escape_sandbox(sandbox, filename):
    (sandbox.SANDBOX_DIR.parent / "outside.txt").write_text("secret")
    assert sandbox.read_sandbox_file(filename).startswith("Invalid filename")


def test_read_rejects_absolute_path_outside_sandbox(sandbox):
    secret = sandbox.SANDBOX_DIR.parent / "secret.txt"
    secret.write_text("secret")
    assert sandbox.read_sandbox_file(str(secret)).startswith("Invalid filename")


def test_paths_inside_sandbox_subfolder_are_allowed(sandbox):
    (sandbox.SANDBOX_DIR / "pkg").mkdir()
    assert sandbox.write_sandbox_file("pkg/../pkg/mod.py", "x = 1").startswith("Wrote")
    assert sandbox.read_sandbox_file("pkg/mod.py") == "x = 1"


def _completed(returncode=0, stdout="", stderr=""):
    return SimpleNamespace(returncode=returncode, stdout=stdout, stderr=stderr)


def test_run_returns_stdout_stderr_and_exit_code(sandbox, monkeypatch):
    sandbox.write_sandbox_file("test_backend.py", "")
    calls = []

    def fake_run(cmd, **kwargs):
        calls.append((cmd, kwargs))
        return _completed(1, stdout="", stderr="FAILED (failures=1)\nTraceback ...")
    monkeypatch.setattr(sandbox.subprocess, "run", fake_run)

    output = sandbox.run_sandbox_python("test_backend.py")

    assert "Exit code: 1" in output
    assert "FAILED (failures=1)" in output
    assert "Traceback" in output
    cmd, kwargs = calls[0]
    assert cmd[0:3] == ["docker", "run", "--rm"]
    assert cmd[-3:] == ["uv", "run", "test_backend.py"]
    assert kwargs["timeout"] == sandbox.RUN_TIMEOUT_SECONDS
    assert kwargs["capture_output"] is True


def test_run_passes_normalised_relative_name(sandbox, monkeypatch):
    (sandbox.SANDBOX_DIR / "pkg").mkdir()
    sandbox.write_sandbox_file("pkg/app.py", "")
    captured = {}
    monkeypatch.setattr(sandbox.subprocess, "run", lambda cmd, **kw: captured.setdefault("cmd", cmd) and _completed())

    sandbox.run_sandbox_python("pkg/./app.py")

    assert captured["cmd"][-1] == "pkg/app.py"


def test_run_timeout_is_reported_not_raised(sandbox, monkeypatch):
    sandbox.write_sandbox_file("slow.py", "")

    def fake_run(cmd, **kwargs):
        raise subprocess.TimeoutExpired(cmd, kwargs["timeout"])
    monkeypatch.setattr(sandbox.subprocess, "run", fake_run)

    assert "timed out" in sandbox.run_sandbox_python("slow.py")


@pytest.mark.parametrize("filename", ["missing.py", "../outside.py"])
def test_run_rejects_missing_or_escaping_files_without_docker(sandbox, monkeypatch, filename):
    monkeypatch.setattr(sandbox.subprocess, "run", lambda *a, **k: pytest.fail("docker must not run"))
    result = sandbox.run_sandbox_python(filename)
    assert result.startswith(("No such file", "Invalid filename"))


def test_reset_sandbox_wipes_and_reinitialises(sandbox, monkeypatch):
    sandbox.write_sandbox_file("old.py", "")
    commands = []
    monkeypatch.setattr(sandbox.subprocess, "run", lambda cmd, **kw: commands.append((cmd, kw["cwd"])))

    sandbox.reset_sandbox()

    assert list(sandbox.SANDBOX_DIR.iterdir()) == []
    assert commands == [
        (["uv", "init", "--bare", "--no-workspace", "--python", "3.13"], sandbox.SANDBOX_DIR),
        (["uv", "add", "gradio"], sandbox.SANDBOX_DIR),
    ]


def test_tools_opt_out_of_caching(sandbox):
    assert len(sandbox.sandbox_tools) == 4
    assert all(t.cache_function() is False for t in sandbox.sandbox_tools)


# ======================= main.py =======================

@pytest.fixture
def vibe_main(load_module, monkeypatch):
    module = load_module(PROJECT, "vibe_app.main", _crewai_stubs(), extra_path="src")
    team = MagicMock()
    monkeypatch.setattr(module, "VibeCodingTeam", team)
    monkeypatch.setattr(module, "reset_sandbox", MagicMock())
    return module, team.return_value.crew.return_value


def test_every_yaml_placeholder_has_an_input(vibe_main):
    module, _ = vibe_main
    placeholders = set()
    for name in ("tasks.yaml", "agents.yaml"):
        placeholders |= set(re.findall(r"\{(\w+)\}", (CONFIG_DIR / name).read_text(encoding="utf-8")))

    assert placeholders, "expected at least {requirements} in the YAML config"
    assert placeholders <= set(module.build_inputs())
    assert placeholders <= set(module.build_inputs({"any": "payload"}))


def test_build_inputs_defaults(vibe_main):
    module, _ = vibe_main
    assert module.build_inputs() == {"requirements": module.requirements}


def test_build_inputs_trigger_payload_can_override_requirements(vibe_main):
    module, _ = vibe_main
    inputs = module.build_inputs({"requirements": "A todo app"})
    assert inputs["requirements"] == "A todo app"
    assert inputs["crewai_trigger_payload"] == {"requirements": "A todo app"}


@pytest.mark.parametrize("payload", [{"other": 1}, ["list"], "text"])
def test_build_inputs_trigger_payload_without_requirements(vibe_main, payload):
    module, _ = vibe_main
    inputs = module.build_inputs(payload)
    assert inputs["requirements"] == module.requirements
    assert inputs["crewai_trigger_payload"] == payload


def test_run_resets_sandbox_and_kicks_off(vibe_main):
    module, crew = vibe_main
    module.run()
    module.reset_sandbox.assert_called_once()
    crew.kickoff.assert_called_once_with(inputs={"requirements": module.requirements})


def test_train_uses_requirements(vibe_main, monkeypatch):
    module, crew = vibe_main
    monkeypatch.setattr(sys, "argv", ["train", "3", "training.pkl"])
    module.train()
    crew.train.assert_called_once_with(n_iterations=3, filename="training.pkl", inputs={"requirements": module.requirements})


def test_test_uses_requirements(vibe_main, monkeypatch):
    module, crew = vibe_main
    monkeypatch.setattr(sys, "argv", ["test", "2", "gpt-4o-mini"])
    module.test()
    crew.test.assert_called_once_with(n_iterations=2, eval_llm="gpt-4o-mini", inputs={"requirements": module.requirements})


def test_run_with_trigger_passes_payload(vibe_main, monkeypatch):
    module, crew = vibe_main
    monkeypatch.setattr(sys, "argv", ["run_with_trigger", json.dumps({"requirements": "A blog"})])
    module.run_with_trigger()
    inputs = crew.kickoff.call_args.kwargs["inputs"]
    assert inputs["requirements"] == "A blog"


def test_run_with_trigger_invalid_json_keeps_cause(vibe_main, monkeypatch):
    module, _ = vibe_main
    monkeypatch.setattr(sys, "argv", ["run_with_trigger", "{not json"])
    with pytest.raises(Exception, match="Invalid JSON") as excinfo:
        module.run_with_trigger()
    assert isinstance(excinfo.value.__cause__, json.JSONDecodeError)


def test_run_errors_keep_original_cause(vibe_main):
    module, crew = vibe_main
    crew.kickoff.side_effect = KeyError("boom")
    with pytest.raises(Exception, match="running the crew") as excinfo:
        module.run()
    assert isinstance(excinfo.value.__cause__, KeyError)
