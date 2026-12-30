import json
import os
import re
import subprocess
from pathlib import Path

import pytest
import yaml

from dev.tests.workflows.test_romanian_conjugation import Workflow


def run_translation(
    pytestconfig: pytest.Config,
    tmp_path: Path,
    filename: str,
    count: str = "",
    timeout: str = "",
    titles: tuple[str, ...] = (),
) -> subprocess.CompletedProcess[bytes]:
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
        "gh": 'cat "$PR_FIXTURE"',
        "git": "exit 0",
        "timeout": 'printf "%s\\n" "$@" > "$TEST_CAPTURE"',
    }.items():
        executable = bin_dir / name
        executable.write_text(f"#!/bin/sh\n{body}\n")
        executable.chmod(0o755)
    capture = tmp_path / "arguments"
    prs = tmp_path / "pull-requests.json"
    prs.write_text(json.dumps([{"title": title} for title in titles]), encoding="utf-8")
    env = {
        **os.environ,
        "PATH": f"{bin_dir}:{os.environ['PATH']}",
        "TEST_CAPTURE": str(capture),
        "PR_FIXTURE": str(prs),
        "INPUT_LANG": "ro",
        "INPUT_COUNT": count,
        "INPUT_TIMEOUT_MINUTES": timeout,
        "OPENAI_API_KEY": "test",
        "GITHUB_RUN_ID": "1",
    }
    return subprocess.run(["bash", "-c", script], env=env, capture_output=True)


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
    result = run_translation(pytestconfig, tmp_path, filename, count, timeout)
    assert result.returncode == 0, result.stderr
    args = (tmp_path / "arguments").read_text().splitlines()
    assert args[2] == f"{expected_timeout}m"
    assert args[args.index("--count") + 1] == expected_count


@pytest.mark.parametrize("filename", ["translate-verb-xml.md", "translate-verb-xml.lock.yml"])
@pytest.mark.parametrize(
    "title", ["[translations] Verb XML", "[translations] Verb XML (fr)"]
)
def test_translation_waits_for_existing_pr(
    pytestconfig: pytest.Config, tmp_path: Path, filename: str, title: str
) -> None:
    result = run_translation(pytestconfig, tmp_path, filename, titles=(title,))
    assert result.returncode == 0, result.stderr
    assert not (tmp_path / "arguments").exists()
    assert "skipped this run" in (tmp_path / "agent/translation-run-summary.txt").read_text()


@pytest.mark.parametrize("filename", ["translate-verb-xml.md", "translate-verb-xml.lock.yml"])
def test_unrelated_pr_does_not_block_translation(
    pytestconfig: pytest.Config, tmp_path: Path, filename: str
) -> None:
    result = run_translation(pytestconfig, tmp_path, filename, titles=("Other changes",))
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "arguments").exists()


@pytest.mark.parametrize("language", ["es", "ca", "fr", "it", "pt", "ro"])
def test_pull_request_title_includes_language(
    pytestconfig: pytest.Config, language: str
) -> None:
    directory = pytestconfig.rootpath / ".github/workflows"
    source = (directory / "translate-verb-xml.md").read_text(encoding="utf-8")
    prefix = re.search(r'(?m)^    title-prefix: "([^"]+)"$', source)
    title = re.search(r"draft pull request titled `([^`]+)`", source)
    assert prefix is not None
    assert title is not None
    assert prefix.group(1) + title.group(1).replace("<lang>", language) == (
        f"[translations] Verb XML ({language})"
    )
    lock = (directory / "translate-verb-xml.lock.yml").read_text(encoding="utf-8")
    assert ".github/workflows/translate-verb-xml.md" in lock
