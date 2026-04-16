from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from .assets import AssetPreprocessor
from .mermaid import MermaidRenderer

YAML_FRONT_MATTER_RE = re.compile(
    r'^---[ \t]*\r?\n(.*?)\r?\n(?:---|\.\.\.)\ *(?:\r?\n|$)',
    re.DOTALL,
)

MERMAID_BLOCK_PATTERN = re.compile(
    r"(?P<fence>^[`~]{3,})[ \t]*mermaid[^\n]*\n(?P<body>.*?)(?:\n(?P=fence)[ \t]*$)",
    re.MULTILINE | re.DOTALL,
)


@dataclass(slots=True)
class PreprocessResult:
    markdown_text: str
    resource_paths: list[Path] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    info_messages: list[str] = field(default_factory=list)
    metadata: dict[str, str] = field(default_factory=dict)


class MarkdownPreprocessor:
    def __init__(self, mermaid_renderer: MermaidRenderer) -> None:
        self.mermaid_renderer = mermaid_renderer
        self.asset_preprocessor = AssetPreprocessor()

    @staticmethod
    def _extract_yaml_metadata(source_text: str) -> tuple[dict[str, str], str]:
        match = YAML_FRONT_MATTER_RE.match(source_text)
        if not match:
            return {}, source_text
        yaml_body = match.group(1)
        stripped_text = source_text[match.end():]
        metadata: dict[str, str] = {}
        for line in yaml_body.splitlines():
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            colon_pos = line.find(':')
            if colon_pos < 1:
                continue
            key = line[:colon_pos].strip()
            value = line[colon_pos + 1:].strip()
            if len(value) >= 2 and value[0] in ('"', "'") and value[-1] == value[0]:
                value = value[1:-1]
            if key and value:
                metadata[key] = value
        return metadata, stripped_text

    def preprocess(self, source_text: str, temp_dir: Path, source_dir: Path) -> PreprocessResult:
        metadata, source_text = self._extract_yaml_metadata(source_text)
        assets_dir = temp_dir / "generated_assets"
        asset_result = self.asset_preprocessor.rewrite_assets(source_text, source_dir, assets_dir)
        warnings = list(asset_result.warnings)
        info_messages = list(asset_result.info_messages)
        diagram_count = 0

        def replace_block(match: re.Match[str]) -> str:
            nonlocal diagram_count
            diagram_count += 1
            result = self.mermaid_renderer.render(
                source=match.group("body").strip(),
                output_dir=assets_dir,
                stem=f"mermaid_{diagram_count:03d}",
            )
            if result.image_path is None:
                if result.warning:
                    warnings.append(result.warning)
                return (
                    "\n> Mermaid diagram omitted during conversion.\n"
                    "> Install @mermaid-js/mermaid-cli and rerun to embed it.\n"
                )

            info_messages.append(f"Rendered Mermaid diagram {diagram_count} -> {result.image_path.name}")
            relative_path = result.image_path.relative_to(temp_dir).as_posix()
            return f"\n![Mermaid diagram {diagram_count}]({relative_path})\n"

        processed_text = MERMAID_BLOCK_PATTERN.sub(replace_block, asset_result.markdown_text)

        return PreprocessResult(
            markdown_text=processed_text,
            resource_paths=asset_result.resource_paths,
            warnings=warnings,
            info_messages=info_messages,
            metadata=metadata,
        )
