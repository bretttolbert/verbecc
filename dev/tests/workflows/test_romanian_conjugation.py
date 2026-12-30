import json
import os
import subprocess
from pathlib import Path

import pytest
import yaml


@pytest.fixture(params=["source", "lock"])
def workflow(request: pytest.FixtureRequest, pytestconfig: pytest.Config) -> dict:
    directory = pytestconfig.rootpath / ".github/workflows"
    if request.param == "source":
        text = (directory / "romanian-conjugation.md").read_text(encoding="utf-8")
        return yaml.safe_load(text.split("---", 2)[1])
    return yaml.safe_load(
        (directory / "romanian-conjugation.lock.yml").read_text(encoding="utf-8")
    )


def selection_script(workflow: dict) -> str:
    if "pre-agent-steps" in workflow:
        steps = workflow["pre-agent-steps"]
    else:
        steps = workflow["jobs"]["agent"]["steps"]
    return next(
        step["run"] for step in steps if step.get("name") == "Select a Romanian infinitive"
    )


@pytest.fixture
def run_selection(tmp_path: Path, workflow: dict):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    gh = bin_dir / "gh"
    gh.write_text('#!/bin/sh\ncat "$PR_FIXTURE"\nexit "${GH_STATUS:-0}"\n')
    gh.chmod(0o755)
    (tmp_path / "sitecustomize.py").write_text(
        "import os\nimport secrets\n"
        "secrets.choice = lambda items: items[int(os.environ['CHOICE_INDEX'])]\n"
    )
    verbs = tmp_path / "src/verbecc/data/xml/verbs/verbs-ro.xml"
    verbs.parent.mkdir(parents=True)
    verbs.write_text("<verbs><v><i>cânta</i></v><v><i>lucra</i></v></verbs>")
    prs = tmp_path / "pull-requests.json"
    script = selection_script(workflow).replace("/tmp/gh-aw/agent", str(tmp_path / "agent"))

    def run(
        event: str,
        titles: list[str],
        index: int = 0,
        gh_status: int = 0,
        infinitive: str = "",
    ):
        prs.write_text(json.dumps([{"title": title} for title in titles]), encoding="utf-8")
        env = {
            **os.environ,
            "PATH": f"{bin_dir}:{os.environ['PATH']}",
            "PYTHONPATH": str(tmp_path),
            "PR_FIXTURE": str(prs),
            "GITHUB_EVENT_NAME": event,
            "INPUT_INFINITIVE": infinitive,
            "CHOICE_INDEX": str(index),
            "GH_STATUS": str(gh_status),
        }
        return subprocess.run(
            ["bash", "-c", script], cwd=tmp_path, env=env, capture_output=True, text=True
        )

    return run


@pytest.mark.parametrize(("index", "expected"), [(0, "cânta"), (1, "lucra")])
@pytest.mark.parametrize("event", ["schedule", "workflow_dispatch"])
def test_random_selection_can_choose_each_candidate(
    run_selection, tmp_path, event, index, expected
):
    result = run_selection(event, [], index)
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "agent/romanian-selection.txt").read_text().strip() == expected


def test_manual_selection_excludes_open_pr_verbs(run_selection, tmp_path):
    result = run_selection("workflow_dispatch", ["[romanian] Fix conjugation of CA\u0302NTA"])
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "agent/romanian-selection.txt").read_text().strip() == "lucra"


def test_manual_input_overrides_random_selection(run_selection, tmp_path):
    result = run_selection("workflow_dispatch", [], index=1, infinitive="  ca\u0302nta  ")
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "agent/romanian-selection.txt").read_text().strip() == "cânta"


def test_manual_input_with_open_pr_is_skipped(run_selection, tmp_path):
    result = run_selection(
        "workflow_dispatch", ["[romanian] Fix conjugation of CÂNTA"], infinitive="cânta"
    )
    assert result.returncode == 0, result.stderr
    assert "already open; skipped this run" in (
        tmp_path / "agent/romanian-selection.txt"
    ).read_text()


def test_invalid_manual_input_is_rejected(run_selection):
    result = run_selection("workflow_dispatch", [], infinitive="a cânta")
    assert result.returncode != 0
    assert "Infinitive must contain only letters" in result.stderr


def test_scheduled_run_skips_open_romanian_pr(run_selection, tmp_path):
    result = run_selection("schedule", ["[romanian] Fix conjugation of cânta"])
    assert result.returncode == 0, result.stderr
    assert "skipped this scheduled run" in (
        tmp_path / "agent/romanian-selection.txt"
    ).read_text()


def test_exhausted_candidates_and_pr_lookup_failure_are_errors(run_selection):
    result = run_selection(
        "workflow_dispatch",
        ["[romanian] Fix conjugation of cânta", "[romanian] Fix conjugation of lucra"],
    )
    assert result.returncode != 0
    assert "No Romanian verbs remain" in result.stderr
    assert run_selection("workflow_dispatch", [], gh_status=1).returncode != 0


def test_schedule_is_hourly(workflow):
    assert workflow[True]["schedule"] == [{"cron": "23 * * * *"}]
    assert "infinitive" in workflow[True]["workflow_dispatch"]["inputs"]
