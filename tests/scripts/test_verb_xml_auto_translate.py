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

    assert script.process_file(path, "fr", translator, None, False) == 4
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
    assert script.process_file(path, "es", translator, 1, True) == 1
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


def test_successes_persist_when_next_request_fails(tmp_path: Path) -> None:
    path = tmp_path / "verbs-es.xml"
    path.write_bytes(b"<verbs-es><v><i>uno</i><t>x</t></v><v><i>dos</i><t>x</t></v></verbs-es>")

    class FailingTranslator(FakeTranslator):
        def translate(self, language: str, infinitive: str) -> str:
            if infinitive == "dos":
                raise ValueError("No translation")
            return super().translate(language, infinitive)

    with pytest.raises(ValueError, match="No translation"):
        script.process_file(path, "es", FailingTranslator(), None, False)
    assert [verb.infinitive for verb in script.find_pending(path.read_bytes(), "es")] == ["dos"]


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


def test_rejects_external_changes(tmp_path: Path) -> None:
    path = tmp_path / "verbs-es.xml"
    path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="changed while processing"):
        script.save_atomically(path, b"old", b"new")
    assert path.read_bytes() == b"changed"
