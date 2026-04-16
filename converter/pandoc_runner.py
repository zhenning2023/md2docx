from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path


class PandocError(RuntimeError):
    """Raised when Pandoc conversion fails."""


class PandocRunner:
    def __init__(self) -> None:
        self.pandoc_path = shutil.which("pandoc")
        if self.pandoc_path is None:
            raise PandocError("Pandoc is not installed or not available on PATH.")

    def convert_markdown(
        self,
        input_path: Path,
        output_path: Path,
        resource_paths: list[Path],
        reference_doc: Path | None = None,
    ) -> None:
        command = [
            self.pandoc_path,
            str(input_path),
            "--from",
            "markdown",
            "--to",
            "docx",
            "--output",
            str(output_path),
            "--standalone",
        ]

        normalized_resource_paths = [str(path.resolve()) for path in resource_paths if path.exists()]
        if normalized_resource_paths:
            command.extend(["--resource-path", os.pathsep.join(normalized_resource_paths)])

        if reference_doc is not None:
            command.extend(["--reference-doc", str(reference_doc)])

        completed = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
        )
        if completed.returncode != 0:
            stderr = completed.stderr.strip() or completed.stdout.strip() or "Unknown error"
            raise PandocError(f"Pandoc failed to convert the document: {stderr}")
