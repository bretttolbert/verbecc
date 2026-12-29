import io
import json
import logging
import subprocess
import sys
from email.message import Message
from pathlib import Path
from typing import NoReturn
from urllib.error import HTTPError, URLError
from urllib.request import Request
from xml.etree import ElementTree

import pytest

from dev.scripts import verb_xml_auto_translate as script


class FakeTranslator(script.Translator):
    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    def translate(self, language: str, infinitive: str) -> str:
        self.calls.append((language, infinitive))
        return "go & see"


@pytest.mark.parametrize(
    "command",
    [
        ["dev/scripts/verb_xml_auto_translate.py"],
        ["-m", "dev.scripts.verb_xml_auto_translate"],
    ],
)
def test_cli_runs_as_script_and_module(command: list[str]) -> None:
    root = Path(__file__).resolve().parents[2]
    result = subprocess.run(
        [sys.executable, *command, "--count", "0"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "Verb translation finished" in result.stderr


def test_process_file_preserves_xml_and_fills_empty_elements(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "verbs-fr.xml"
    original = (
        b'<?xml version="1.0" encoding="utf-8"?>\n'
        b"<!-- <v> comment -->\n<verbs-fr>\n"
        b"<v><i>habler</i><t>x</t> <aspirate-h /> </v>\n"
        b"<v><i>exister</i><t>x</t><xr><en>exist</en></xr></v>\n"
        b"<v><i>aller</i><t>x</t><xr/></v>\n"
        b"<v><i>voir</i><t>x</t><xr><en /></xr></v>\n"
        b"<v><i>aimer</i><t>x</t><xr><en>  </en></xr></v>\n"
        b"</verbs-fr>\n"
    )
    path.write_bytes(original)
    translator = FakeTranslator()
    monkeypatch.setattr(script.logger, "propagate", True)
    caplog.set_level(logging.INFO, logger=script.logger.name)

    assert script.process_file(path, "fr", translator, None, False) == script.ProcessResult(4, 0)
    expected = original.replace(b" <aspirate-h /> </v>", b" <aspirate-h /> <xr><en>go &amp; see</en></xr></v>")
    expected = expected.replace(b"<xr/>", b"<xr><en>go &amp; see</en></xr>")
    expected = expected.replace(b"<en />", b"<en >go &amp; see</en>")
    expected = expected.replace(b"<en>  </en>", b"<en>  go &amp; see</en>")
    assert path.read_bytes() == expected
    assert len(ElementTree.parse(path).getroot().findall("v")) == 5
    assert script.find_pending(path.read_bytes(), "fr") == []
    assert [verb for _, verb in translator.calls] == ["habler", "aller", "voir", "aimer"]
    assert "Before: <v><i>aller</i><t>x</t><xr/></v>" in caplog.text
    assert "After:  <v><i>aller</i><t>x</t><xr><en>go &amp; see</en></xr></v>" in caplog.text
    assert "Before: <v><i>voir</i><t>x</t><xr><en /></xr></v>" in caplog.text


def test_dry_run_and_count_leave_file_untouched(tmp_path: Path) -> None:
    path = tmp_path / "verbs-es.xml"
    original = b"<verbs-es><v><i>uno</i><t>x</t></v><v><i>dos</i><t>x</t></v></verbs-es>"
    path.write_bytes(original)
    translator = FakeTranslator()
    assert script.process_file(path, "es", translator, 1, True) == script.ProcessResult(1, 0)
    assert path.read_bytes() == original
    assert translator.calls == [(script.LANGUAGES["es"], "uno")]


def test_cli_dry_run_logs_exact_xml_before_and_after(tmp_path: Path) -> None:
    path = tmp_path / "verbs-fr.xml"
    original = (
        b"<verbs-fr>\n"
        b"<v><i>habler</i><t>x</t> <aspirate-h /> </v>\n"
        b"<v><i>aller</i><t>x</t><xr/></v>\n"
        b"<v><i>voir</i><t>x</t><xr><en /></xr></v>\n"
        b"</verbs-fr>\n"
    )
    path.write_bytes(original)
    runner = """
import io
import json
import sys
from pathlib import Path
from dev.scripts import verb_xml_auto_translate as script

script.VERBS_DIR = Path(sys.argv[1])
def fake_open(request, timeout):
    return io.BytesIO(json.dumps({
        "choices": [{"message": {"content": '{"translation":"go & see"}'}}]
    }).encode())
script.urlopen = fake_open
sys.argv = ["verb_xml_auto_translate.py", "--lang", "fr", "--count", "3", "--sleep", "0", "--dry-run"]
raise SystemExit(script.main())
"""
    result = subprocess.run(
        [sys.executable, "-c", runner, str(tmp_path)],
        env={"OPENAI_API_KEY": "test-key"},
        text=True,
        capture_output=True,
        check=True,
    )
    output = result.stdout + result.stderr
    assert "Starting verb translation" in output
    assert "found 3 missing translations; processing 3" in output
    assert "Requesting translation for habler" in output
    assert "Before: <v><i>habler</i><t>x</t> <aspirate-h /> </v>" in output
    assert "After:  <v><i>habler</i><t>x</t> <aspirate-h /> <xr><en>go &amp; see</en></xr></v>" in output
    assert "Before: <v><i>aller</i><t>x</t><xr/></v>" in output
    assert "After:  <v><i>aller</i><t>x</t><xr><en>go &amp; see</en></xr></v>" in output
    assert "Before: <v><i>voir</i><t>x</t><xr><en /></xr></v>" in output
    assert "After:  <v><i>voir</i><t>x</t><xr><en >go &amp; see</en></xr></v>" in output
    assert "dry run; no files changed" in output
    assert "test-key" not in output
    assert path.read_bytes() == original


@pytest.mark.parametrize("dry_run", [False, True])
def test_continues_after_translation_failure(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch, dry_run: bool
) -> None:
    path = tmp_path / "verbs-es.xml"
    original = (
        b"<verbs-es><v><i>uno</i><t>x</t></v><v><i>dos</i><t>x</t></v>"
        b"<v><i>tres</i><t>x</t></v></verbs-es>"
    )
    path.write_bytes(original)

    calls: list[str] = []

    def open_url(request: Request, timeout: int) -> io.BytesIO:
        payload = request.data
        assert isinstance(payload, bytes)
        infinitive = ["uno", "dos", "tres"][len(calls)]
        assert f'\\"verb\\": \\"{infinitive}\\"'.encode() in payload
        calls.append(infinitive)
        content = json.dumps({"translation": None if infinitive == "dos" else "go & see"})
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": content}}]}).encode())

    translator = script.Translator("test-key", "test-model", 0, 1, 0, 0)
    monkeypatch.setattr(script, "urlopen", open_url)
    monkeypatch.setattr(script.logger, "propagate", True)
    caplog.set_level(logging.INFO, logger=script.logger.name)
    result = script.process_file(path, "es", translator, None, dry_run)
    assert result.attempted == 3
    assert result.failed == 1
    assert calls == ["uno", "dos", "tres"]
    assert "[es] Skipping dos: No translation returned for dos" in caplog.text
    assert "completed 2 translation(s), skipped 1" in caplog.text
    if dry_run:
        assert path.read_bytes() == original
    else:
        assert [verb.infinitive for verb in script.find_pending(path.read_bytes(), "es")] == ["dos"]


def test_continues_after_save_error(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    path = tmp_path / "verbs-es.xml"
    path.write_bytes(b"<verbs-es><v><i>uno</i><t>x</t></v><v><i>dos</i><t>x</t></v></verbs-es>")
    original_save = script.save_atomically
    saves = 0

    def save_with_one_failure(path: Path, original: bytes, updated: bytes) -> None:
        nonlocal saves
        saves += 1
        if saves == 1:
            raise OSError("Temporary write failure")
        original_save(path, original, updated)

    monkeypatch.setattr(script, "save_atomically", save_with_one_failure)
    result = script.process_file(path, "es", FakeTranslator(), None, False)
    assert result == script.ProcessResult(2, 1)
    assert [verb.infinitive for verb in script.find_pending(path.read_bytes(), "es")] == ["uno"]


def test_retry_backoff_and_request_payload(monkeypatch: pytest.MonkeyPatch) -> None:
    requests: list[Request] = []
    sleeps: list[float] = []

    def open_url(request: Request, timeout: int) -> io.BytesIO:
        requests.append(request)
        if len(requests) == 1:
            headers = Message()
            headers["Retry-After"] = "3"
            raise HTTPError(request.full_url, 429, "rate limited", headers, None)
        if len(requests) == 2:
            raise URLError("temporary")
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": '{"translation":"go & see"}'}}]}).encode())

    monkeypatch.setattr(script, "urlopen", open_url)
    monkeypatch.setattr(script.time, "sleep", sleeps.append)
    monkeypatch.setattr(script.time, "monotonic", lambda: 0.0)
    translator = script.Translator("test-key", "test-model", 0, 3, 2, 10)
    assert translator.translate("français", "aller") == "go & see"
    assert sleeps == [3.0, 0.0, 4, 0.0]
    payload = requests[0].data
    assert isinstance(payload, bytes)
    assert json.loads(payload)["model"] == "test-model"
    assert requests[0].get_header("Authorization") == "Bearer test-key"


@pytest.mark.parametrize(
    ("model_translation", "expected"),
    [
        ("to fly; to hover", "fly; hover"),
        (" To fly;to hover;  TO glide ", "fly;hover;  glide"),
        ("to be able to fly; travel to town", "be able to fly; travel to town"),
        ("today; together", "today; together"),
    ],
)
def test_normalizes_model_translations(
    monkeypatch: pytest.MonkeyPatch, model_translation: str, expected: str
) -> None:
    def open_url(request: Request, timeout: int) -> io.BytesIO:
        content = json.dumps({"translation": model_translation})
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": content}}]}).encode())

    monkeypatch.setattr(script, "urlopen", open_url)
    translator = script.Translator("test-key", "test-model", 0, 1, 0, 0)
    assert translator.translate("français", "voler") == expected


def test_saves_and_previews_normalized_translation(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    path = tmp_path / "verbs-fr.xml"
    path.write_text("<verbs-fr><v><i>voler</i><t>x</t></v></verbs-fr>", encoding="utf-8")

    def open_url(request: Request, timeout: int) -> io.BytesIO:
        content = json.dumps({"translation": "to fly; to hover"})
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": content}}]}).encode())

    monkeypatch.setattr(script, "urlopen", open_url)
    monkeypatch.setattr(script.logger, "propagate", True)
    caplog.set_level(logging.INFO, logger=script.logger.name)
    translator = script.Translator("test-key", "test-model", 0, 1, 0, 0)
    assert script.process_file(path, "fr", translator, 1, False) == script.ProcessResult(1, 0)
    assert "<en>fly; hover</en>" in path.read_text(encoding="utf-8")
    assert "After:  <v><i>voler</i><t>x</t><xr><en>fly; hover</en></xr></v>" in caplog.text


def test_rejects_translation_containing_only_infinitive_marker(monkeypatch: pytest.MonkeyPatch) -> None:
    def open_url(request: Request, timeout: int) -> io.BytesIO:
        return io.BytesIO(b'{"choices":[{"message":{"content":"{\\"translation\\":\\"to \\"}"}}]}')

    monkeypatch.setattr(script, "urlopen", open_url)
    translator = script.Translator("test-key", "test-model", 0, 1, 0, 0)
    with pytest.raises(ValueError, match="No translation"):
        translator.translate("français", "voler")


def test_non_retryable_and_invalid_responses_fail(monkeypatch: pytest.MonkeyPatch) -> None:
    translator = script.Translator("test-key", "test-model", 0, 3, 1, 10)

    def rejected(request: Request, timeout: int) -> NoReturn:
        raise HTTPError(request.full_url, 401, "unauthorized", Message(), None)

    monkeypatch.setattr(script, "urlopen", rejected)
    with pytest.raises(HTTPError) as error:
        translator.translate("français", "aller")
    assert error.value.code == 401

    def empty_response(request: Request, timeout: int) -> io.BytesIO:
        return io.BytesIO(b'{"choices":[{"message":{"content":"{\\"translation\\":null}"}}]}')

    monkeypatch.setattr(script, "urlopen", empty_response)
    with pytest.raises(ValueError, match="No translation"):
        translator.translate("français", "aller")


@pytest.mark.parametrize(
    ("response", "error"),
    [
        ([], "expected an object"),
        ({"choices": []}, "missing choices"),
        ({"choices": [None]}, "expected a choice object"),
        ({"choices": [{"message": None}]}, "missing message"),
        ({"choices": [{"message": {"content": None}}]}, "missing message content"),
        ({"choices": [{"message": {"content": "[]"}}]}, "expected an object"),
    ],
)
def test_invalid_response_shapes_are_rejected(
    monkeypatch: pytest.MonkeyPatch, response: object, error: str
) -> None:
    def open_url(request: Request, timeout: int) -> io.BytesIO:
        return io.BytesIO(json.dumps(response).encode())

    monkeypatch.setattr(script, "urlopen", open_url)
    translator = script.Translator("test-key", "test-model", 0, 1, 0, 0)
    with pytest.raises(ValueError, match=error):
        translator.translate("français", "aller")


def test_cli_applies_global_count_and_language(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    for language in ("ca", "es"):
        (tmp_path / f"verbs-{language}.xml").write_text(
            f"<verbs-{language}><v><i>first</i><t>x</t></v><v><i>second</i><t>x</t></v></verbs-{language}>"
        )
    translator = FakeTranslator()
    monkeypatch.setattr(script, "VERBS_DIR", tmp_path)

    def create_translator(*args: object) -> FakeTranslator:
        return translator

    monkeypatch.setattr(script, "Translator", create_translator)
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(sys, "argv", ["translate", "--lang", "es", "--count", "1"])
    assert script.main() == 0
    assert translator.calls == [(script.LANGUAGES["es"], "first")]
    assert len(script.find_pending((tmp_path / "verbs-es.xml").read_bytes(), "es")) == 1
    assert len(script.find_pending((tmp_path / "verbs-ca.xml").read_bytes(), "ca")) == 2


def test_cli_count_is_shared_between_languages(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    for language in ("ca", "es"):
        (tmp_path / f"verbs-{language}.xml").write_text(
            f"<verbs-{language}><v><i>first</i><t>x</t></v><v><i>second</i><t>x</t></v></verbs-{language}>"
        )
    translator = FakeTranslator()

    def create_translator(*args: object) -> FakeTranslator:
        return translator

    monkeypatch.setattr(script, "LANGUAGES", {"ca": "Catalan", "es": "Spanish"})
    monkeypatch.setattr(script, "VERBS_DIR", tmp_path)
    monkeypatch.setattr(script, "Translator", create_translator)
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(sys, "argv", ["translate", "--count", "3"])
    assert script.main() == 0
    assert translator.calls == [("Catalan", "first"), ("Catalan", "second"), ("Spanish", "first")]
    assert len(script.find_pending((tmp_path / "verbs-es.xml").read_bytes(), "es")) == 1


def test_cli_continues_across_languages_and_counts_failures(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    for language in ("ca", "es"):
        (tmp_path / f"verbs-{language}.xml").write_text(
            f"<verbs-{language}><v><i>first</i><t>x</t></v><v><i>second</i><t>x</t></v></verbs-{language}>"
        )

    class FailingTranslator(FakeTranslator):
        def translate(self, language: str, infinitive: str) -> str:
            if language == "Catalan" and infinitive == "first":
                self.calls.append((language, infinitive))
                raise URLError("temporary network failure")
            return super().translate(language, infinitive)

    translator = FailingTranslator()

    def create_translator(*args: object) -> FailingTranslator:
        return translator

    monkeypatch.setattr(script, "LANGUAGES", {"ca": "Catalan", "es": "Spanish"})
    monkeypatch.setattr(script, "VERBS_DIR", tmp_path)
    monkeypatch.setattr(script, "Translator", create_translator)
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(sys, "argv", ["translate", "--count", "3"])
    assert script.main() == 1
    assert translator.calls == [("Catalan", "first"), ("Catalan", "second"), ("Spanish", "first")]
    assert [verb.infinitive for verb in script.find_pending((tmp_path / "verbs-ca.xml").read_bytes(), "ca")] == ["first"]
    assert [verb.infinitive for verb in script.find_pending((tmp_path / "verbs-es.xml").read_bytes(), "es")] == ["second"]


def test_cli_skips_unreadable_file_and_continues(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    (tmp_path / "verbs-es.xml").write_text("<verbs-es><v><i>first</i><t>x</t></v></verbs-es>")
    translator = FakeTranslator()

    def create_translator(*args: object) -> FakeTranslator:
        return translator

    monkeypatch.setattr(script, "LANGUAGES", {"ca": "Catalan", "es": "Spanish"})
    monkeypatch.setattr(script, "VERBS_DIR", tmp_path)
    monkeypatch.setattr(script, "Translator", create_translator)
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(sys, "argv", ["translate"])
    assert script.main() == 1
    assert translator.calls == [("Spanish", "first")]


def test_rejects_external_changes(tmp_path: Path) -> None:
    path = tmp_path / "verbs-es.xml"
    path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="changed while processing"):
        script.save_atomically(path, b"old", b"new")
    assert path.read_bytes() == b"changed"
