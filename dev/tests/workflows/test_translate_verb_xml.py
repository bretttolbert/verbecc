import os
import subprocess
from pathlib import Path

import pytest
import yaml

from dev.tests.workflows.test_romanian_conjugation import Workflow


@pytest.mark.parametrize("filename", ["translate-verb-xml.md", "translate-verb-xml.lock.yml"])
@pytest.mark.parametrize(
    ("count", "timeout", "expected_count", "expected_timeout"),
    [("", "", "3000", "300"), ("7", "12", "7", "12"), ("0", "1", "0", "1")],
)
def test_translation_count_and_timeout(
    pytestconfig: pytest.Config,
    tmp_path: Path,
    filename: str,
    count: str,
    timeout: str,
    expected_count: str,
    expected_timeout: str,
) -> None:
    text = (pytestconfig.rootpath / ".github/workflows" / filename).read_text()
    if filename.endswith(".md"):
        text = text.split("---", 2)[1]
    workflow: Workflow = yaml.load(text, Loader=yaml.BaseLoader)
    if "pre-agent-steps" in workflow:
        steps = workflow["pre-agent-steps"]
    else:
        assert "jobs" in workflow
        steps = workflow["jobs"]["agent"]["steps"]
    script = next(
        step["run"] for step in steps if step.get("name") == "Translate and validate one language"
    ).replace("/tmp/gh-aw/agent", str(tmp_path / "agent"))

    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name, body in {
        "gh": "echo 0",
        "git": "exit 0",
        "timeout": 'printf "%s\\n" "$@" > "$TEST_CAPTURE"',
    }.items():
        executable = bin_dir / name
        executable.write_text(f"#!/bin/sh\n{body}\n")
        executable.chmod(0o755)
    capture = tmp_path / "arguments"
    env = {
        **os.environ,
        "PATH": f"{bin_dir}:{os.environ['PATH']}",
        "TEST_CAPTURE": str(capture),
        "INPUT_LANG": "ro",
        "INPUT_COUNT": count,
        "INPUT_TIMEOUT_MINUTES": timeout,
        "OPENAI_API_KEY": "test",
        "GITHUB_RUN_ID": "1",
    }
    subprocess.run(["bash", "-c", script], env=env, check=True, capture_output=True)
    args = capture.read_text().splitlines()
    assert args[2] == f"{expected_timeout}m"
    assert args[args.index("--count") + 1] == expected_count
