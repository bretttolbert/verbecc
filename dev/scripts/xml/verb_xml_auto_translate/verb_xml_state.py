from dataclasses import dataclass, field


@dataclass
class VerbState:
    infinitive: list[str] = field(default_factory=list[str])
    en_text: list[str] = field(default_factory=list[str])
    xr_count: int = 0
    en_count: int = 0
    xr_start: int = 0
    xr_end: int = 0
    en_start: int = 0
    en_end: int = 0
    start: int = 0
