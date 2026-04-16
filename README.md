# mdtoword

A small Markdown-to-Word converter that uses Pandoc for the main `.md -> .docx`
conversion flow and can preprocess Mermaid code blocks into images when
`@mermaid-js/mermaid-cli` is installed.

## Features

- Convert Markdown files into `.docx`
- Preserve common Markdown structures through Pandoc
- Copy local image assets into a controlled temp bundle before conversion
- Normalize Markdown image paths and HTML `<img>` tags
- Detect Mermaid code blocks and render them before conversion
- Use a default `templates/reference.docx` styled for a Chinese single-column journal layout
- Post-process the generated docx for abstract, keywords, captions, references, title, and table styling

## Mermaid Diagram Support

The tool can render Mermaid diagrams when `@mermaid-js/mermaid-cli` is installed.

**Common Issue - Black Diagrams:** If your Mermaid diagrams appear all black in Word, this is usually caused by the transparent background combined with certain themes. Use `--mermaid-background white` to fix this:

```powershell
python mdtoword.py .\examples\demo.md --mermaid-background white
```

**Available Themes:**
- `default` - Standard Mermaid theme (recommended)
- `neutral` - Neutral colors
- `dark` - Dark theme
- `forest` - Green forest theme
- `base` - Minimal base theme

**Background Options:**
- `white` - White background (recommended, fixes black diagram issues)
- `transparent` - Transparent background (may cause rendering issues)
- Any CSS color value (e.g., `#f0f0f0`, `lightgray`)

## Requirements

- Python 3.11+
- Pandoc available on `PATH`
- Optional: Node.js + `@mermaid-js/mermaid-cli` for Mermaid diagrams

Install Mermaid CLI if you want Mermaid diagrams embedded into the Word file:

```powershell
npm.cmd install -g @mermaid-js/mermaid-cli
```

Regenerate the default Word template if you want to refresh it:

```powershell
python .\scripts\generate_reference_doc.py
```

## Usage

Convert a Markdown file:

```powershell
python mdtoword.py .\examples\demo.md
```

Choose a custom output file:

```powershell
python mdtoword.py .\examples\demo.md -o .\output\demo.docx
```

Keep temporary files for debugging:

```powershell
python mdtoword.py .\examples\demo.md --keep-temp
```

Use a custom Word style template:

```powershell
python mdtoword.py .\examples\demo.md --reference-doc .\templates\reference.docx
```

Customize Mermaid diagram rendering:

```powershell
# Use SVG format instead of PNG
python mdtoword.py .\examples\demo.md --mermaid-format svg

# Use a different theme (default, neutral, dark, forest, base)
python mdtoword.py .\examples\demo.md --mermaid-theme forest

# Use white background instead of transparent (fixes black diagram issues)
python mdtoword.py .\examples\demo.md --mermaid-background white

# Combine options
python mdtoword.py .\examples\demo.md --mermaid-theme default --mermaid-background white
```

## Metadata via YAML Front Matter

Add a YAML block at the top of your Markdown file to inject journal-style metadata:

```markdown
---
author: "张三¹, 李四²"
affiliation: "¹XX大学电子信息学院; ²YY研究所"
fund: "国家自然科学基金项目（编号：62171XXX）资助"
corresponding: "通信作者：张三，E-mail: xxx@example.com"
header: "期刊名称 Vol.X No.X 20XX"
---

# 论文标题
```

Supported keys:

| Key | Style applied | Description |
| --- | --- | --- |
| `author` | `Author Line` (centered 仿宋 10.5pt) | Author names, inserted after title |
| `affiliation` | `Affiliation Line` (centered 宋体 9pt) | Institutional affiliations |
| `fund` | `Fund Note` (justified 宋体 9pt) | Funding acknowledgement |
| `corresponding` | `Fund Note` | Corresponding author note |
| `header` | Page header (centered 宋体 9pt) | Running head shown on every page |

The `## 摘要` / `## Abstract` section headings are automatically removed and replaced
with inline bold labels **摘 要：** / **Abstract:** prepended to the first paragraph.

## Default Template

The generated `reference.docx` now targets a Chinese single-column journal-style paper:

- A4 page size with single-column layout
- Body text in 10.5pt `宋体` / `Times New Roman`
- Centered title in 18pt `黑体`
- Metadata lines in `仿宋`
- Compact abstract, keywords, bibliography, and code-block styles
- Centered page number in the footer
- Figure captions centered below figures
- Table captions centered above tables
- Tables post-processed into centered three-line tables with no vertical rules

## Notes

- Relative image paths are copied into a generated asset bundle before Pandoc runs.
- HTML `<img>` tags are normalized into Markdown image syntax when possible.
- Tables and math are handled by Pandoc, then refined in the docx post-process step.
- Mermaid diagrams are rendered with a neutral theme and a larger export width when `mmdc`
  is available.
- If a local image is missing, the converter prints a warning with the missing path.
