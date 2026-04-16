---
author: "张三¹, 李四²"
affiliation: "¹XX大学电子信息学院; ²YY研究所"
fund: "国家自然科学基金项目（编号：62171XXX）资助"
corresponding: "通信作者：张三，E-mail: xxx@example.com"
header: "期刊名称 Vol.X No.X 20XX"
---

# Demo Document

This sample exercises the main conversion path.

## Table

| Item | Value |
| --- | --- |
| Alpha | 1 |
| Beta | 2 |

## Images

Markdown image with a space in the file name:

![Sample chart](<./assets/sample chart.png>)

HTML image using the same file:

<img src="./assets/sample chart.png" alt="HTML chart" width="240" />

## Math

Inline math: $E = mc^2$

Block math:

$$
\int_0^1 x^2 dx = \frac{1}{3}
$$

## Mermaid

```mermaid
flowchart TD
    A[Markdown] --> B[Preprocess]
    B --> C[Pandoc]
    C --> D[Word]
```
