from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class MermaidRenderResult:
    image_path: Path | None
    warning: str | None = None


class MermaidRenderer:
    def __init__(
        self,
        output_format: str = "png",
        theme: str = "default",
        scale: int = 2,
        width: int = 1600,
        background: str = "white",
    ) -> None:
        self.output_format = output_format
        self.theme = theme
        self.scale = scale
        self.width = width
        self.background = background
        self._mmdc_path = self._detect_mmdc()

    @property
    def is_available(self) -> bool:
        return self._mmdc_path is not None

    def render(self, source: str, output_dir: Path, stem: str) -> MermaidRenderResult:
        if not self.is_available:
            return MermaidRenderResult(
                image_path=None,
                warning=(
                    "Found Mermaid content but 'mmdc' is not installed. "
                    "Install @mermaid-js/mermaid-cli to render diagrams."
                ),
            )

        output_dir.mkdir(parents=True, exist_ok=True)
        source_path = output_dir / f"{stem}.mmd"
        config_path = output_dir / "mermaid-config.json"
        image_path = output_dir / f"{stem}.{self.output_format}"
        source_path.write_text(source, encoding="utf-8")
        config_path.write_text(json.dumps(self._build_config(), ensure_ascii=False, indent=2), encoding="utf-8")

        command = [
            self._mmdc_path,
            "-i",
            str(source_path),
            "-o",
            str(image_path),
            "-e",
            self.output_format,
            "-b",
            self.background,
            "-t",
            self.theme,
            "-c",
            str(config_path),
            "-s",
            str(self.scale),
            "-w",
            str(self.width),
        ]
        completed = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
        )
        if completed.returncode != 0:
            stderr = completed.stderr.strip() or completed.stdout.strip() or "Unknown error"
            return MermaidRenderResult(
                image_path=None,
                warning=f"Failed to render Mermaid diagram '{stem}': {stderr}",
            )
        if not image_path.exists():
            return MermaidRenderResult(
                image_path=None,
                warning=f"Mermaid renderer reported success but no output file was created for '{stem}'.",
            )

        return MermaidRenderResult(image_path=image_path)

    @staticmethod
    def _detect_mmdc() -> str | None:
        search_roots = []
        try:
            search_roots.append(Path.cwd())
        except OSError:
            pass
        search_roots.append(Path(__file__).resolve().parents[1])

        for root in search_roots:
            for candidate in (
                root / "node_modules" / ".bin" / "mmdc.cmd",
                root / "node_modules" / ".bin" / "mmdc",
                root / "node_modules" / ".bin" / "mmdc.ps1",
            ):
                if candidate.exists():
                    return str(candidate)

        for candidate in ("mmdc", "mmdc.cmd", "mmdc.ps1"):
            resolved = shutil.which(candidate)
            if resolved is not None:
                return resolved
        return None

    def _build_config(self) -> dict[str, object]:
        return {
            "theme": self.theme,
            "look": "default",
            "fontFamily": "Calibri, Microsoft YaHei, sans-serif",
            "securityLevel": "loose",
            "flowchart": {
                "htmlLabels": True,
                "curve": "basis",
                "useMaxWidth": False,
            },
            "sequence": {
                "useMaxWidth": False,
            },
            "gantt": {
                "useMaxWidth": False,
            },
        }
