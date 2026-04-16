from __future__ import annotations

import hashlib
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import unquote, urlparse

MARKDOWN_IMAGE_PATTERN = re.compile(r"!\[(?P<alt>[^\]]*)\]\((?P<target>[^\n]+?)\)")
HTML_IMAGE_PATTERN = re.compile(r"<img\b(?P<attrs>[^>]*)>", re.IGNORECASE)
ATTRIBUTE_PATTERN = re.compile(r"(?P<name>[A-Za-z_:][-A-Za-z0-9_:.]*)\s*=\s*(['\"])(?P<value>.*?)\2")
TITLE_PATTERN = re.compile(r'^(?P<path><[^>]+>|.+?)(?:\s+"(?P<title>[^"]*)")?$')


@dataclass(slots=True)
class AssetRewriteResult:
    markdown_text: str
    warnings: list[str] = field(default_factory=list)
    info_messages: list[str] = field(default_factory=list)
    resource_paths: list[Path] = field(default_factory=list)


class AssetPreprocessor:
    def rewrite_assets(self, markdown_text: str, source_dir: Path, asset_dir: Path) -> AssetRewriteResult:
        asset_dir.mkdir(parents=True, exist_ok=True)
        copied_assets: dict[Path, str] = {}
        warnings: list[str] = []
        info_messages: list[str] = []

        rewritten_html = HTML_IMAGE_PATTERN.sub(
            lambda match: self._replace_html_image(
                match,
                source_dir,
                asset_dir,
                copied_assets,
                warnings,
                info_messages,
            ),
            markdown_text,
        )
        rewritten_markdown = MARKDOWN_IMAGE_PATTERN.sub(
            lambda match: self._replace_markdown_image(
                match,
                source_dir,
                asset_dir,
                copied_assets,
                warnings,
                info_messages,
            ),
            rewritten_html,
        )

        has_assets = any(asset_dir.iterdir())
        return AssetRewriteResult(
            markdown_text=rewritten_markdown,
            warnings=warnings,
            info_messages=info_messages,
            resource_paths=[asset_dir] if has_assets else [],
        )

    def _replace_markdown_image(
        self,
        match: re.Match[str],
        source_dir: Path,
        asset_dir: Path,
        copied_assets: dict[Path, str],
        warnings: list[str],
        info_messages: list[str],
    ) -> str:
        alt_text = match.group("alt")
        raw_target = match.group("target").strip()
        path_text, title = self._split_target_and_title(raw_target)
        rewritten_target = self._rewrite_target(
            path_text,
            source_dir,
            asset_dir,
            copied_assets,
            warnings,
            info_messages,
        )
        if rewritten_target is None:
            return match.group(0)

        return self._build_markdown_image(alt_text, rewritten_target, title=title)

    def _replace_html_image(
        self,
        match: re.Match[str],
        source_dir: Path,
        asset_dir: Path,
        copied_assets: dict[Path, str],
        warnings: list[str],
        info_messages: list[str],
    ) -> str:
        attrs = self._parse_attributes(match.group("attrs"))
        raw_src = attrs.get("src")
        if not raw_src:
            return match.group(0)

        rewritten_target = self._rewrite_target(
            raw_src,
            source_dir,
            asset_dir,
            copied_assets,
            warnings,
            info_messages,
        )
        if rewritten_target is None:
            return match.group(0)

        attr_parts: list[str] = []
        width = self._normalize_dimension(attrs.get("width"))
        height = self._normalize_dimension(attrs.get("height"))
        if width:
            attr_parts.append(f"width={width}")
        if height:
            attr_parts.append(f"height={height}")

        return self._build_markdown_image(
            alt_text=attrs.get("alt", ""),
            target=rewritten_target,
            title=attrs.get("title"),
            attribute_suffix=("{" + " ".join(attr_parts) + "}") if attr_parts else "",
        )

    def _rewrite_target(
        self,
        raw_target: str,
        source_dir: Path,
        asset_dir: Path,
        copied_assets: dict[Path, str],
        warnings: list[str],
        info_messages: list[str],
    ) -> str | None:
        normalized_target = self._normalize_target(raw_target)
        if not normalized_target:
            return None
        if self._is_generated_asset(normalized_target):
            return normalized_target.replace('\\', '/')
        if self._is_remote_target(normalized_target):
            return normalized_target

        source_path = self._resolve_local_target(normalized_target, source_dir)
        if source_path is None or not source_path.exists():
            warnings.append(f"Missing local image: {raw_target}")
            return None

        if source_path.is_dir():
            warnings.append(f"Image target points to a directory: {raw_target}")
            return None

        if source_path in copied_assets:
            return copied_assets[source_path]

        safe_name = self._build_asset_name(source_path)
        destination = asset_dir / safe_name
        shutil.copy2(source_path, destination)
        relative_target = destination.relative_to(asset_dir.parent).as_posix()
        copied_assets[source_path] = relative_target
        info_messages.append(f"Copied image asset -> {destination.name}")
        return relative_target

    @staticmethod
    def _parse_attributes(attribute_text: str) -> dict[str, str]:
        attrs: dict[str, str] = {}
        for match in ATTRIBUTE_PATTERN.finditer(attribute_text):
            attrs[match.group("name").lower()] = unquote(match.group("value").strip())
        return attrs

    @staticmethod
    def _split_target_and_title(raw_target: str) -> tuple[str, str | None]:
        candidate = raw_target.strip()
        match = TITLE_PATTERN.match(candidate)
        if not match:
            return candidate, None

        path_text = match.group("path").strip()
        title = match.group("title")
        return path_text, title

    @staticmethod
    def _normalize_target(raw_target: str) -> str:
        target = raw_target.strip()
        if target.startswith("<") and target.endswith(">"):
            target = target[1:-1]
        return unquote(target.strip())

    @staticmethod
    def _is_generated_asset(target: str) -> bool:
        normalized = target.replace('\\', '/').lstrip('./')
        return normalized.startswith('generated_assets/')

    @staticmethod
    def _is_remote_target(target: str) -> bool:
        parsed = urlparse(target)
        return parsed.scheme in {"http", "https", "data"}

    @staticmethod
    def _resolve_local_target(target: str, source_dir: Path) -> Path | None:
        parsed = urlparse(target)
        if parsed.scheme == "file":
            path_text = unquote(parsed.path)
            if re.match(r"^/[A-Za-z]:", path_text):
                path_text = path_text[1:]
            candidate = Path(path_text)
        else:
            candidate = Path(target)
            if not candidate.is_absolute():
                candidate = source_dir / candidate

        try:
            return candidate.resolve()
        except OSError:
            return None

    @staticmethod
    def _build_asset_name(source_path: Path) -> str:
        safe_stem = re.sub(r"[^A-Za-z0-9._-]+", "_", source_path.stem).strip("._") or "image"
        digest = hashlib.sha1(str(source_path).encode("utf-8")).hexdigest()[:8]
        return f"{safe_stem}-{digest}{source_path.suffix.lower()}"

    @staticmethod
    def _normalize_dimension(value: str | None) -> str | None:
        if not value:
            return None

        normalized = value.strip()
        if re.fullmatch(r"\d+(?:\.\d+)?", normalized):
            return f"{normalized}px"
        if re.fullmatch(r"\d+(?:\.\d+)?(?:px|cm|mm|in|pt|%)", normalized, re.IGNORECASE):
            return normalized.lower()
        return None

    @staticmethod
    def _build_markdown_image(
        alt_text: str,
        target: str,
        title: str | None = None,
        attribute_suffix: str = "",
    ) -> str:
        formatted_target = target.replace('\\', '/')
        if any(ch.isspace() for ch in formatted_target):
            formatted_target = f"<{formatted_target}>"

        title_suffix = f' "{title}"' if title else ""
        return f"![{alt_text}]({formatted_target}{title_suffix}){attribute_suffix}"
