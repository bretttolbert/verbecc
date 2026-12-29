from dataclasses import dataclass


@dataclass
class ProcessResult:
    attempted: int
    failed: int
