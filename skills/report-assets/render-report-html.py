#!/usr/bin/env python3
"""Render one or more fixed-format skill reports (usability-audit
Step 5/6 markdown output) into a single self-contained HTML file, using
a skill-specific template plus this directory's shared CSS/JS. This is
NOT a general markdown converter — it only handles the specific
headings/tables/blockquotes/code-fences/rules the report template
actually produces.
"""
import argparse
import html
import re
import sys
import tempfile
from pathlib import Path

ASSETS_DIR = Path(__file__).resolve().parent

VERDICT_CLASS = {
    "\U0001F7E2": "verdict-success",  # green
    "\U0001F7E1": "verdict-warning",  # yellow
    "\U0001F534": "verdict-error",    # red
}


def _inline(text):
    text = html.escape(text)
    text = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)",
                  r'<img class="inline-shot" src="\2" alt="\1" loading="lazy">', text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*(.+?)\*", r"<em>\1</em>", text)
    text = re.sub(r"`(.+?)`", r"<code>\1</code>", text)
    return text


def _table_cells(row):
    row = row.strip().strip("|")
    return [c.strip() for c in row.split("|")]


def _heading_class(text):
    stripped = text.strip()
    for emoji, klass in VERDICT_CLASS.items():
        if stripped.startswith(emoji):
            return klass
    return None


def convert_report_markdown(md_text):
    lines = md_text.splitlines()
    parts = []
    i = 0
    in_table = False
    in_code = False
    code_lines = []

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if stripped.startswith("```"):
            if not in_code:
                in_code = True
                code_lines = []
            else:
                in_code = False
                parts.append(f"<pre><code>{html.escape(chr(10).join(code_lines))}</code></pre>")
            i += 1
            continue
        if in_code:
            code_lines.append(line)
            i += 1
            continue

        if not stripped:
            if in_table:
                parts.append("</tbody></table>")
                in_table = False
            i += 1
            continue

        if stripped == "---":
            if in_table:
                parts.append("</tbody></table>")
                in_table = False
            parts.append("<hr>")
            i += 1
            continue

        heading_match = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if heading_match:
            if in_table:
                parts.append("</tbody></table>")
                in_table = False
            level = len(heading_match.group(1))
            text = heading_match.group(2)
            klass = _heading_class(text)
            cls_attr = f' class="{klass}"' if klass else ""
            parts.append(f"<h{level}{cls_attr}>{_inline(text)}</h{level}>")
            i += 1
            continue

        if stripped.startswith(">"):
            if in_table:
                parts.append("</tbody></table>")
                in_table = False
            parts.append(f"<blockquote>{_inline(stripped.lstrip('>').strip())}</blockquote>")
            i += 1
            continue

        if stripped.startswith("|"):
            if not in_table:
                in_table = True
                header_cells = _table_cells(stripped)
                parts.append("<table><thead><tr>" +
                              "".join(f"<th>{_inline(c)}</th>" for c in header_cells) +
                              "</tr></thead><tbody>")
                i += 2  # header row + the |---|---| separator row
                continue
            cells = _table_cells(stripped)
            parts.append("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in cells) + "</tr>")
            i += 1
            continue

        if in_table:
            parts.append("</tbody></table>")
            in_table = False
        parts.append(f"<p>{_inline(stripped)}</p>")
        i += 1

    if in_table:
        parts.append("</tbody></table>")

    return "\n".join(parts)


def build_screenshots_html(screenshots_dir, already_cited=None):
    if not screenshots_dir:
        return ""
    already_cited = already_cited or set()
    shots = sorted(Path(screenshots_dir).glob("*.png"))
    shots = [p for p in shots if p.name not in already_cited]
    if not shots:
        return ""
    items = "\n".join(
        f'<div class="shot"><img src="screenshots/{p.name}" '
        f'alt="{html.escape(p.stem)}" loading="lazy"></div>'
        for p in shots
    )
    return (f'<section class="screenshots"><h2>Screenshots</h2>'
            f'<div class="shot-grid">{items}</div></section>')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template")
    parser.add_argument("--report", action="append", default=[],
                         help="path[:label] — repeatable for multi-persona runs")
    parser.add_argument("--out")
    parser.add_argument("--screenshots-dir", default=None)
    parser.add_argument("--title", default="Report")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args(argv)

    if args.selftest:
        _run_selftest()
        return

    if not args.template or not args.report or not args.out:
        parser.error("--template, --report (at least one), and --out are required")

    template_text = Path(args.template).read_text()
    css_text = (ASSETS_DIR / "lightbox.css").read_text()
    js_text = (ASSETS_DIR / "lightbox.js").read_text()

    body_sections = []
    for entry in args.report:
        path_str, _, label = entry.partition(":")
        md_text = Path(path_str).read_text()
        fragment = convert_report_markdown(md_text)
        if label:
            body_sections.append(
                f'<section class="persona-report"><h1 class="persona-label">'
                f'{html.escape(label)}</h1>{fragment}</section>'
            )
        else:
            body_sections.append(fragment)

    body_html = "\n".join(body_sections)
    cited = set(re.findall(r'src="screenshots/([^"]+)"', body_html))

    output = template_text
    output = output.replace("{{TITLE}}", html.escape(args.title))
    output = output.replace("{{SHARED_CSS}}", css_text)
    output = output.replace("{{SHARED_JS}}", js_text)
    output = output.replace("{{BODY}}", body_html)
    output = output.replace("{{SCREENSHOTS}}", build_screenshots_html(args.screenshots_dir, already_cited=cited))

    Path(args.out).write_text(output)
    print(f"Wrote {args.out}")


def _check_template_wiring(template_rel_path):
    """Run a real report-template.html through the actual placeholder
    substitution main() performs, and confirm nothing is left over --
    catches a future template/script placeholder-name mismatch that the
    unit-level convert_report_markdown()/build_screenshots_html() checks
    below can't see, since they never touch the template files at all."""
    template_path = ASSETS_DIR / template_rel_path
    output = template_path.read_text()
    output = output.replace("{{TITLE}}", "Test Title")
    output = output.replace("{{SHARED_CSS}}", (ASSETS_DIR / "lightbox.css").read_text())
    output = output.replace("{{SHARED_JS}}", (ASSETS_DIR / "lightbox.js").read_text())
    output = output.replace("{{BODY}}", "<p>test body</p>")
    output = output.replace("{{SCREENSHOTS}}", "")
    assert "{{" not in output, f"{template_path} has an unreplaced placeholder"


def _run_selftest():
    _check_template_wiring("../usability-audit/report-template.html")


    assert convert_report_markdown("## Title") == "<h2>Title</h2>"
    assert convert_report_markdown("**bold** and `code`") == \
        "<p><strong>bold</strong> and <code>code</code></p>"
    assert convert_report_markdown("> a quote") == "<blockquote>a quote</blockquote>"
    assert convert_report_markdown("---") == "<hr>"
    table_md = "| A | B |\n|---|---|\n| 1 | 2 |"
    result = convert_report_markdown(table_md)
    assert "<table>" in result and "<th>A</th>" in result and "<td>1</td>" in result
    fence_md = "```\nline1\nline2\n```"
    assert convert_report_markdown(fence_md) == "<pre><code>line1\nline2</code></pre>"
    assert build_screenshots_html(None) == ""
    heading_with_verdict = convert_report_markdown("## \U0001F7E2 Green — Page")
    assert 'class="verdict-success"' in heading_with_verdict
    assert convert_report_markdown("*Copy and paste into Slack or your issue tracker:*") == \
        "<p><em>Copy and paste into Slack or your issue tracker:</em></p>"
    assert convert_report_markdown("**bold** and *italic*") == \
        "<p><strong>bold</strong> and <em>italic</em></p>"

    img_result = convert_report_markdown("![a screenshot](screenshots/step-jordan-01.png)")
    assert img_result == (
        '<p><img class="inline-shot" src="screenshots/step-jordan-01.png" '
        'alt="a screenshot" loading="lazy"></p>'
    )

    table_with_img = (
        "| Step | What Jordan did |\n|---|---|\n"
        "| 1 | Clicked ![shot](screenshots/step-jordan-01.png) |"
    )
    img_table_result = convert_report_markdown(table_with_img)
    assert '<img class="inline-shot" src="screenshots/step-jordan-01.png"' in img_table_result

    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "step-jordan-01.png").write_bytes(b"\x89PNG\r\n")
        Path(tmp, "full-page.png").write_bytes(b"\x89PNG\r\n")
        gallery = build_screenshots_html(tmp, already_cited={"step-jordan-01.png"})
        assert "step-jordan-01.png" not in gallery
        assert "full-page.png" in gallery

    print("All selftest assertions passed.")


if __name__ == "__main__":
    main()
