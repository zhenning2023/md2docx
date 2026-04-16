from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(slots=True)
class ConversionResult:
    output_path: Path
    warnings: list[str] = field(default_factory=list)
    info_messages: list[str] = field(default_factory=list)
    temp_dir: Path | None = None
