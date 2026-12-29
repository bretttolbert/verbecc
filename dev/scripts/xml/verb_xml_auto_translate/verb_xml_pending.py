from dataclasses import dataclass
from xml.sax.saxutils import escape


@dataclass
class PendingVerb:
    infinitive: str
    start: int
    end: int
    replacement_prefix: bytes
    replacement_suffix: bytes
    element_start: int
    element_end: int

    def replacement(self, translation: str) -> bytes:
        return (
            self.replacement_prefix
            + escape(translation).encode("utf-8")
            + self.replacement_suffix
        )
