from __future__ import annotations

import argparse
from pathlib import Path

from .pipeline import MarkdownToDocxConverter


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mdtoword",
        description="Convert Markdown files into Word .docx documents.",
    )
    parser.add_argument("input", type=Path, help="Path to the source Markdown file.")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Path to the output .docx file. Defaults to <input>.docx.",
    )
    parser.add_argument(
        "--reference-doc",
        type=Path,
        help="Optional Pandoc reference.docx to control Word styles.",
    )
    parser.add_argument(
        "--keep-temp",
        action="store_true",
        help="Keep the temporary working directory for debugging.",
    )
    parser.add_argument(
        "--mermaid-format",
        choices=("png", "svg"),
        default="png",
        help="Output format used for Mermaid diagrams when mmdc is available.",
    )
    parser.add_argument(
        "--mermaid-theme",
        choices=("default", "neutral", "dark", "forest", "base"),
        default="default",
        help="Theme for Mermaid diagrams (default: default).",
    )
    parser.add_argument(
        "--mermaid-background",
        default="white",
        help="Background color for Mermaid diagrams (default: white). Use 'transparent' for transparent background.",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    converter = MarkdownToDocxConverter(
        reference_doc=args.reference_doc,
        keep_temp=args.keep_temp,
        mermaid_output_format=args.mermaid_format,
        mermaid_theme=args.mermaid_theme,
        mermaid_background=args.mermaid_background,
    )
    result = converter.convert(args.input, args.output)

    print(f"Created: {result.output_path}")
    if result.temp_dir is not None:
        print(f"Temp dir: {result.temp_dir}")

    if result.info_messages:
        print("\nInfo:")
        for message in result.info_messages:
            print(f"  - {message}")

    if result.warnings:
        print("\nWarnings:")
        for message in result.warnings:
            print(f"  - {message}")

    return 0
