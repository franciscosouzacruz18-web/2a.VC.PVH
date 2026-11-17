#!/usr/bin/env python3
"""Convert a pipeline Markdown output into simple HTML for Google Docs import.

Google Drive converts <h1>-<h3>, <p>, <b>, <i> and <br> into native Docs
formatting when the HTML is uploaded with contentMimeType "text/html".

Rules (deterministic, no LLM):
- Lines that are exactly a section anchor (RELATÓRIO, FUNDAMENTAÇÃO,
  DISPOSITIVO, ...) become centered <h2>.
- "#", "##", "###" headings become <h1>/<h2>/<h3>.
- "---" separators are dropped.
- **bold** -> <b>, *italic* -> <i>.
- Markdown tables (| a | b |) -> bordered <table> (header row as <th>).
- "- item" / "1. item" lists -> <ul>/<ol>; "> text" -> indented quote block.
- Blank lines separate paragraphs; consecutive lines inside a paragraph are
  joined with <br> (keeps signature blocks on separate lines).
- Body paragraphs are justified; the signature block (last line starting
  with the judge's title) is centered.

Usage:
    python scripts/md_para_html.py --input minuta.md --output minuta.html
"""
import argparse
import html
import re
import sys
from pathlib import Path

SECTION_ANCHORS = {
    "RELATÓRIO",
    "FUNDAMENTAÇÃO",
    "DISPOSITIVO",
    "DECISÃO",
    "SENTENÇA",
}

P_STYLE = 'style="text-align: justify; line-height: 1.5;"'
CENTER_STYLE = 'style="text-align: center; line-height: 1.5;"'
SIGNATURE_RE = re.compile(r"^(JUIZ|JUÍZA|DESEMBARGADOR|MINISTRO|MINISTRA)\b", re.IGNORECASE)


def inline(text: str) -> str:
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*\*(.+?)\*\*\*", r"<b><i>\1</i></b>", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<![\*\w])\*(?!\s)(.+?)(?<!\s)\*(?![\*\w])", r"<i>\1</i>", text)
    return text


def convert(md: str, title: str = "") -> str:
    out = []
    block: list[str] = []

    def flush():
        if block:
            style = CENTER_STYLE if len(block) > 1 and SIGNATURE_RE.match(block[-1]) else P_STYLE
            out.append(f"<p {style}>" + "<br>".join(inline(l) for l in block) + "</p>")
            block.clear()

    table: list[str] = []
    items: list[tuple[str, str]] = []  # (tag, text)
    quote: list[str] = []

    def flush_table():
        if not table:
            return
        rows = [[c.strip() for c in r.strip().strip("|").split("|")] for r in table]
        rows = [r for r in rows if not all(re.fullmatch(r":?-{2,}:?", c) for c in r if c)]
        cell = 'style="border: 1px solid #999; padding: 4px; vertical-align: top;"'
        html_rows = []
        for i, r in enumerate(rows):
            tag = "th" if i == 0 and len(table) > 1 and re.search(r"-{2,}", table[1]) else "td"
            html_rows.append("<tr>" + "".join(f"<{tag} {cell}>{inline(c)}</{tag}>" for c in r) + "</tr>")
        out.append('<table style="border-collapse: collapse; width: 100%;">' + "".join(html_rows) + "</table>")
        table.clear()

    def flush_items():
        if not items:
            return
        tag = items[0][0]
        out.append(f"<{tag}>" + "".join(f"<li>{inline(t)}</li>" for _, t in items) + f"</{tag}>")
        items.clear()

    def flush_quote():
        if quote:
            out.append('<p style="text-align: justify; margin-left: 4cm; font-size: 10pt;">'
                       + "<br>".join(inline(l) for l in quote) + "</p>")
            quote.clear()

    def flush_all():
        flush()
        flush_table()
        flush_items()
        flush_quote()

    for raw in md.splitlines():
        line = raw.rstrip()
        stripped = line.strip()
        if not stripped:
            flush_all()
            continue
        if stripped.startswith("|"):
            flush()
            flush_items()
            flush_quote()
            table.append(stripped)
            continue
        flush_table()
        m = re.match(r"^([-*+]|\d+[.)])\s+(.*)$", stripped)
        if m and not re.fullmatch(r"-{3,}|\*{3,}", stripped):
            flush()
            flush_quote()
            tag = "ol" if m.group(1)[0].isdigit() else "ul"
            if items and items[0][0] != tag:
                flush_items()
            items.append((tag, m.group(2)))
            continue
        flush_items()
        if stripped.startswith(">"):
            flush()
            quote.append(stripped.lstrip(">").strip())
            continue
        flush_quote()
        if re.fullmatch(r"-{3,}|\*{3,}|_{3,}", stripped):
            flush()
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if m:
            flush()
            level = min(len(m.group(1)), 3)
            out.append(f"<h{level}>{inline(m.group(2))}</h{level}>")
            continue
        if stripped.upper() in SECTION_ANCHORS and stripped == stripped.upper():
            flush()
            out.append(f'<h2 style="text-align: center;">{inline(stripped)}</h2>')
            continue
        block.append(stripped)
    flush_all()

    head = f"<title>{html.escape(title)}</title>" if title else ""
    return (
        "<!DOCTYPE html><html><head><meta charset=\"utf-8\">"
        + head
        + "</head><body>\n"
        + "\n".join(out)
        + "\n</body></html>\n"
    )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", required=True, help="Markdown file")
    ap.add_argument("--output", required=True, help="HTML file to write")
    ap.add_argument("--title", default="", help="Optional <title>")
    args = ap.parse_args()

    src = Path(args.input)
    if not src.is_file() or src.stat().st_size == 0:
        print(f"ERRO: arquivo de entrada ausente ou vazio: {src}", file=sys.stderr)
        return 1
    Path(args.output).write_text(convert(src.read_text(encoding="utf-8"), args.title), encoding="utf-8")
    print(f"OK: {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
