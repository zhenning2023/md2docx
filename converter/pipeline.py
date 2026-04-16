from __future__ import annotations

import shutil
from pathlib import Path
from uuid import uuid4

from .mermaid import MermaidRenderer
from .pandoc_runner import PandocRunner
from .postprocess import JournalPostProcessor
from .preprocess import MarkdownPreprocessor
from .reporter import ConversionResult


class MarkdownToDocxConverter:
    def __init__(
        self,
        reference_doc: Path | None = None,
        keep_temp: bool = False,
        mermaid_output_format: str = "png",
        mermaid_theme: str = "default",
        mermaid_background: str = "white",
    ) -> None:
        self.keep_temp = keep_temp
        self.reference_doc = reference_doc
        self.mermaid_renderer = MermaidRenderer(
            output_format=mermaid_output_format,
            theme=mermaid_theme,
            background=mermaid_background,
        )
        self.preprocessor = MarkdownPreprocessor(self.mermaid_renderer)
        self.pandoc_runner = PandocRunner()
        self.postprocessor = JournalPostProcessor()

    def convert(self, input_path: Path, output_path: Path | None = None) -> ConversionResult:
        input_path = input_path.resolve()
        if not input_path.exists():
            raise FileNotFoundError(f"Input Markdown file does not exist: {input_path}")
        if input_path.suffix.lower() not in {".md", ".markdown"}:
            raise ValueError(f"Unsupported input file type: {input_path.suffix}")

        if output_path is None:
            output_path = input_path.with_suffix(".docx")
        output_path = output_path.resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)

        reference_doc = self._resolve_reference_doc(input_path.parent)
        temp_root = Path.cwd() / ".mdtoword-temp"
        temp_root.mkdir(parents=True, exist_ok=True)
        temp_dir = temp_root / f"job-{uuid4().hex[:8]}"
        temp_dir.mkdir(parents=True, exist_ok=True)

        try:
            source_text = input_path.read_text(encoding="utf-8")
            preprocess_result = self.preprocessor.preprocess(
                source_text,
                temp_dir,
                input_path.parent,
            )

            processed_markdown_path = temp_dir / input_path.name
            processed_markdown_path.write_text(preprocess_result.markdown_text, encoding="utf-8")

            resource_paths = [input_path.parent, temp_dir, *preprocess_result.resource_paths]
            self.pandoc_runner.convert_markdown(
                input_path=processed_markdown_path,
                output_path=output_path,
                resource_paths=resource_paths,
                reference_doc=reference_doc,
            )
            self.postprocessor.process(output_path, preprocess_result.metadata)

            return ConversionResult(
                output_path=output_path,
                warnings=preprocess_result.warnings,
                info_messages=preprocess_result.info_messages,
                temp_dir=temp_dir if self.keep_temp else None,
            )
        finally:
            if not self.keep_temp:
                shutil.rmtree(temp_dir, ignore_errors=True)

    def _resolve_reference_doc(self, base_dir: Path) -> Path | None:
        if self.reference_doc is not None:
            candidate = self.reference_doc.resolve()
            if not candidate.exists():
                raise FileNotFoundError(f"Reference docx does not exist: {candidate}")
            return candidate

        default_candidate = base_dir / "templates" / "reference.docx"
        if default_candidate.exists():
            return default_candidate

        workspace_candidate = Path.cwd() / "templates" / "reference.docx"
        if workspace_candidate.exists():
            return workspace_candidate.resolve()

        return None
