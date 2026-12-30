"""Add missing English translations to the verb XML files using OpenAI."""

import argparse
import json
import logging
import math
import os
import re
import tempfile
import time
from pathlib import Path
from typing import TypeGuard
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from xml.parsers import expat
from xml.sax.saxutils import escape

from verbecc.core.defs.constants.grammar_defines import SUPPORTED_LANGUAGES

if __package__:
    from .verb_xml_pending import PendingVerb
    from .verb_xml_process_result import ProcessResult
    from .verb_xml_state import VerbState
else:
    from verb_xml_pending import PendingVerb
    from verb_xml_process_result import ProcessResult
    from verb_xml_state import VerbState

logger = logging.getLogger(__name__)
VERBS_DIR = Path(__file__).resolve().parents[4] / "src/verbecc/data/xml/verbs"
API_URL = "https://api.openai.com/v1/chat/completions"
LANGUAGES = {str(code): name for code, name in SUPPORTED_LANGUAGES.items()}
TEMPERATURE_MODELS = frozenset(
    {
        "gpt-4.1",
        "gpt-4.1-mini",
        "gpt-4.1-nano",
        "gpt-4o",
        "gpt-4o-mini",
        "gpt-4-turbo",
        "gpt-4",
        "gpt-3.5-turbo",
        "gpt-5-chat-latest",
    }
)
TEMPERATURE_WITHOUT_REASONING_MODELS = frozenset(
    {
        "gpt-6.1-terra",
        "gpt-6-sol",
        "gpt-6-luna",
        "gpt-5.6-sol",
        "gpt-5.6-terra",
        "gpt-5.6-luna",
        "gpt-5.4",
        "gpt-5.4-mini",
        "gpt-5.4-nano",
        "gpt-5.1",
        "gpt-5.2",
    }
)


def supports_temperature(model: str, reasoning_effort: str | None) -> bool:
    return model in TEMPERATURE_MODELS or (
        model in TEMPERATURE_WITHOUT_REASONING_MODELS and reasoning_effort == "none"
    )


def is_object(value: object) -> TypeGuard[dict[object, object]]:
    return isinstance(value, dict)


def is_array(value: object) -> TypeGuard[list[object]]:
    return isinstance(value, list)


def find_pending(data: bytes, language: str) -> list[PendingVerb]:
    """Parse XML and retain byte offsets so unrelated formatting stays untouched."""
    parser = expat.ParserCreate()
    stack: list[str] = []
    pending: list[PendingVerb] = []
    verb: VerbState | None = None

    def start(name: str, _attrs: dict[str, str]) -> None:
        nonlocal verb
        stack.append(name)
        if len(stack) == 1 and name != f"verbs-{language}":
            raise ValueError(f"Expected root element verbs-{language}, got {name}")
        if len(stack) == 2 and name == "v":
            verb = VerbState(start=parser.CurrentByteIndex)
        elif verb is not None and stack[-2:] == ["v", "xr"]:
            verb.xr_count += 1
            verb.xr_start = parser.CurrentByteIndex
        elif verb is not None and stack[-3:] == ["v", "xr", "en"]:
            verb.en_count += 1
            verb.en_start = parser.CurrentByteIndex

    def text(content: str) -> None:
        if verb is None:
            return
        if stack[-2:] == ["v", "i"]:
            verb.infinitive.append(content)
        elif stack[-3:] == ["v", "xr", "en"]:
            verb.en_text.append(content)

    def end(name: str) -> None:
        nonlocal verb
        if verb is not None and stack[-2:] == ["v", "xr"]:
            verb.xr_end = parser.CurrentByteIndex
        elif verb is not None and stack[-3:] == ["v", "xr", "en"]:
            verb.en_end = parser.CurrentByteIndex
        if verb is not None and len(stack) == 2 and name == "v":
            infinitive = "".join(verb.infinitive).strip()
            if not infinitive:
                raise ValueError("Verb is missing its infinitive")
            if verb.xr_count > 1 or verb.en_count > 1:
                raise ValueError(f"{infinitive}: multiple xr or en elements")
            if not "".join(verb.en_text).strip():
                element_end = data.index(b">", parser.CurrentByteIndex) + 1
                if verb.en_count:
                    tag, value_prefix, value_suffix = "en", b"", b""
                    start_pos, end_pos = verb.en_start, verb.en_end
                elif verb.xr_count:
                    tag, value_prefix, value_suffix = "xr", b"<en>", b"</en>"
                    start_pos, end_pos = verb.xr_start, verb.xr_end
                else:
                    position = parser.CurrentByteIndex
                    pending.append(
                        PendingVerb(
                            infinitive,
                            position,
                            position,
                            b"<xr><en>",
                            b"</en></xr>",
                            verb.start,
                            element_end,
                        )
                    )
                    stack.pop()
                    verb = None
                    return
                if data[end_pos - 2 : end_pos] == b"/>":
                    prefix = data[start_pos : end_pos - 2] + b">" + value_prefix
                    suffix = value_suffix + f"</{tag}>".encode()
                    pending.append(
                        PendingVerb(
                            infinitive,
                            start_pos,
                            end_pos,
                            prefix,
                            suffix,
                            verb.start,
                            element_end,
                        )
                    )
                else:
                    pending.append(
                        PendingVerb(
                            infinitive,
                            end_pos,
                            end_pos,
                            value_prefix,
                            value_suffix,
                            verb.start,
                            element_end,
                        )
                    )
            verb = None
        stack.pop()

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = text
    parser.Parse(data, True)
    return pending


class Translator:
    def __init__(
        self,
        api_key: str,
        model: str,
        sleep: float,
        max_attempts: int,
        retry_delay: float,
        max_retry_delay: float,
        reasoning_effort: str | None = None,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.sleep = sleep
        self.max_attempts = max_attempts
        self.retry_delay = retry_delay
        self.max_retry_delay = max_retry_delay
        self.reasoning_effort = reasoning_effort
        self.last_request: float | None = None

    def translate(self, language: str, infinitive: str) -> str:
        payload = json.dumps(
            {
                "model": self.model,
                **(
                    {"temperature": 0.2}
                    if supports_temperature(self.model, self.reasoning_effort)
                    else {}
                ),
                **(
                    {"reasoning_effort": self.reasoning_effort}
                    if self.reasoning_effort is not None
                    else {}
                ),
                "response_format": {"type": "json_object"},
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "Translate the given verb into English. Return only a JSON object with a "
                            '"translation" field containing a concise English verb or phrase. Omit '
                            '"to" at the beginning of each semicolon-separated meaning, but retain it '
                            "where needed elsewhere. If uncertain, return null rather than guessing."
                        ),
                    },
                    {
                        "role": "user",
                        "content": json.dumps(
                            {"language": language, "verb": infinitive},
                            ensure_ascii=False,
                        ),
                    },
                ],
            }
        ).encode("utf-8")
        for attempt in range(self.max_attempts):
            if self.last_request is not None:
                wait = max(0.0, self.sleep - (time.monotonic() - self.last_request))
                if wait:
                    logger.info("Waiting %.1f seconds before the next request", wait)
                time.sleep(wait)
            request = Request(
                API_URL,
                data=payload,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
            )
            logger.info(
                "Requesting translation for %s (%s), model %s, attempt %d/%d",
                infinitive,
                language,
                self.model,
                attempt + 1,
                self.max_attempts,
            )
            self.last_request = time.monotonic()
            try:
                with urlopen(request, timeout=60) as response:
                    result: object = json.load(response)
                if not is_object(result):
                    raise ValueError("Invalid OpenAI response: expected an object")
                choices: object = result.get("choices")
                if not is_array(choices) or not choices:
                    raise ValueError("Invalid OpenAI response: missing choices")
                choice: object = choices[0]
                if not is_object(choice):
                    raise ValueError(
                        "Invalid OpenAI response: expected a choice object"
                    )
                message: object = choice.get("message")
                if not is_object(message):
                    raise ValueError("Invalid OpenAI response: missing message")
                content: object = message.get("content")
                if not isinstance(content, str):
                    raise ValueError("Invalid OpenAI response: missing message content")
                decoded: object = json.loads(content)
                if not is_object(decoded):
                    raise ValueError("Invalid model response: expected an object")
                translation: object = decoded.get("translation")
                if not isinstance(translation, str) or not translation.strip():
                    raise ValueError(f"No translation returned for {infinitive}")
                translation = re.sub(
                    r"(^|;)(\s*)to(?:\s+|$)",
                    r"\1\2",
                    translation.strip(),
                    flags=re.IGNORECASE,
                ).strip()
                if not translation:
                    raise ValueError(f"No translation returned for {infinitive}")
                expat.ParserCreate().Parse(f"<en>{escape(translation)}</en>", True)
                return translation
            except (HTTPError, URLError, TimeoutError) as error:
                if isinstance(error, HTTPError) and error.code == 400:
                    try:
                        body = error.read().decode("utf-8", errors="replace").strip()
                    except OSError as read_error:
                        logger.warning(
                            "Could not read HTTP 400 response: %s", read_error
                        )
                    else:
                        if body:
                            try:
                                details: object = json.loads(body)
                            except json.JSONDecodeError:
                                details = None
                            if is_object(details):
                                api_error: object = details.get("error")
                                if is_object(api_error):
                                    message = api_error.get("message")
                                    if isinstance(message, str) and message.strip():
                                        body = message.strip()
                            logger.error(
                                "HTTP 400 response for %s: %s", infinitive, body
                            )
                retryable = (
                    not isinstance(error, HTTPError)
                    or error.code in (408, 409, 429)
                    or error.code >= 500
                )
                if not retryable or attempt + 1 == self.max_attempts:
                    raise
                delay = min(self.retry_delay * (2**attempt), self.max_retry_delay)
                if isinstance(error, HTTPError):
                    retry_after = error.headers.get("Retry-After")
                    if retry_after:
                        try:
                            retry_seconds = float(retry_after)
                            if math.isfinite(retry_seconds):
                                delay = max(delay, retry_seconds)
                        except ValueError:
                            logger.warning(
                                "Ignoring invalid Retry-After header: %s", retry_after
                            )
                logger.warning(
                    "Request failed (%s); retrying in %.1f seconds", error, delay
                )
                time.sleep(delay)
        raise RuntimeError("Request attempts exhausted")


def save_atomically(path: Path, original: bytes, updated: bytes) -> None:
    if path.read_bytes() != original:
        raise ValueError(f"{path} changed while processing; refusing to overwrite it")
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=path.parent, prefix=f".{path.name}.", delete=False
        ) as stream:
            temporary = Path(stream.name)
            os.fchmod(stream.fileno(), path.stat().st_mode & 0o7777)
            stream.write(updated)
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def process_file(
    path: Path, language: str, translator: Translator, count: int | None, dry_run: bool
) -> ProcessResult:
    logger.info("Scanning %s for missing English translations", path)
    data = path.read_bytes()
    pending = find_pending(data, language)
    total_pending = len(pending)
    if count is not None:
        pending = pending[:count]
    logger.info(
        "%s: found %d missing translations; processing %d",
        path,
        total_pending,
        len(pending),
    )
    offset = 0
    failed = 0
    for index, verb in enumerate(pending, 1):
        logger.info(
            "[%s %d/%d] Translating %s", language, index, len(pending), verb.infinitive
        )
        try:
            translation = translator.translate(LANGUAGES[language], verb.infinitive)
            start, end = verb.start + offset, verb.end + offset
            element_start = verb.element_start + offset
            element_end = verb.element_end + offset
            replacement = verb.replacement(translation)
            before = data[element_start:element_end]
            after = data[element_start:start] + replacement + data[end:element_end]
            logger.info(
                "%s: %s -> %s%s\nBefore: %s\nAfter:  %s",
                language,
                verb.infinitive,
                translation,
                " (dry run)" if dry_run else "",
                before.decode("utf-8"),
                after.decode("utf-8"),
            )
            if not dry_run:
                updated = data[:start] + replacement + data[end:]
                save_atomically(path, data, updated)
                data = updated
                offset += len(replacement) - (end - start)
                logger.info("Saved translation for %s to %s", verb.infinitive, path)
        except (
            OSError,
            ValueError,
            KeyError,
            IndexError,
            TypeError,
            expat.ExpatError,
        ) as error:
            if isinstance(error, HTTPError) and error.code in (401, 403):
                raise
            failed += 1
            logger.error("[%s] Skipping %s: %s", language, verb.infinitive, error)
    logger.info(
        "%s: completed %d translation(s), skipped %d%s",
        path,
        len(pending) - failed,
        failed,
        " (dry run)" if dry_run else "",
    )
    return ProcessResult(attempted=len(pending), failed=failed)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--lang", choices=LANGUAGES, help="Process only this language (default: all)."
    )
    parser.add_argument(
        "--sleep",
        type=float,
        default=5,
        help="Minimum seconds between requests (default: 5).",
    )
    parser.add_argument(
        "-c",
        "--count",
        type=int,
        help="Process at most this many verbs across all languages.",
    )
    parser.add_argument(
        "-n",
        "--dry-run",
        action="store_true",
        help="Request and display translations without saving.",
    )
    parser.add_argument(
        "--model",
        default=os.environ.get("LLM_MODEL", "gpt-6-luna"),
        help="OpenAI model.",
    )
    parser.add_argument(
        "--reasoning-effort",
        choices=("none", "minimal", "low", "medium", "high", "xhigh"),
        help="Reasoning effort for models that support it (default: API default).",
    )
    parser.add_argument(
        "--max-attempts",
        type=int,
        default=5,
        help="Maximum attempts per request (default: 5).",
    )
    parser.add_argument(
        "--retry-delay",
        type=float,
        default=2,
        help="Initial retry delay in seconds (default: 2).",
    )
    parser.add_argument(
        "--max-retry-delay",
        type=float,
        default=60,
        help="Maximum exponential retry delay (default: 60).",
    )
    args = parser.parse_args()
    for option in ("sleep", "retry_delay", "max_retry_delay"):
        value = getattr(args, option)
        if not math.isfinite(value) or value < 0:
            parser.error(
                f"--{option.replace('_', '-')} must be finite and non-negative"
            )
    if args.max_attempts < 1:
        parser.error("--max-attempts must be at least 1")
    if args.count is not None and args.count < 0:
        parser.error("--count must be non-negative")
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    logger.info(
        "Starting verb translation: language=%s, count=%s, dry_run=%s, model=%s",
        args.lang or "all",
        args.count if args.count is not None else "unlimited",
        args.dry_run,
        args.model,
    )
    api_key = os.environ.get("OPENAI_API_KEY") or os.environ.get("LLM_API_KEY")
    if not api_key and args.count != 0:
        logger.error("Set OPENAI_API_KEY or LLM_API_KEY before running this script")
        return 1
    translator = Translator(
        api_key or "",
        args.model,
        args.sleep,
        args.max_attempts,
        args.retry_delay,
        args.max_retry_delay,
        args.reasoning_effort,
    )
    remaining = args.count
    failed_verbs = 0
    failed_files = 0
    try:
        for language in [args.lang] if args.lang else LANGUAGES:
            if remaining == 0:
                break
            try:
                processed = process_file(
                    VERBS_DIR / f"verbs-{language}.xml",
                    language,
                    translator,
                    remaining,
                    args.dry_run,
                )
            except (
                OSError,
                ValueError,
                KeyError,
                IndexError,
                TypeError,
                expat.ExpatError,
            ) as error:
                if isinstance(error, HTTPError) and error.code in (401, 403):
                    logger.error(
                        "OpenAI authentication or authorization failed (HTTP %d); "
                        "check the API key and model access",
                        error.code,
                    )
                    return 1
                failed_files += 1
                logger.error("[%s] Skipping file: %s", language, error)
                continue
            failed_verbs += processed.failed
            if remaining is not None:
                remaining -= processed.attempted
    except KeyboardInterrupt:
        logger.info(
            "Interrupted; %s",
            (
                "no files were changed (dry run)"
                if args.dry_run
                else "completed translations were saved"
            ),
        )
        return 130
    logger.info(
        "Verb translation finished%s",
        " (dry run; no files changed)" if args.dry_run else "",
    )
    if failed_verbs or failed_files:
        logger.error(
            "Skipped %d verb(s) and %d file(s) due to errors",
            failed_verbs,
            failed_files,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
