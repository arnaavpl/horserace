"""Build report/Horserace_report_draft.docx from report/draft.md with pandoc (must be installed).

A4 pages with 2.5 cm margins, 11 pt body text, 9 pt table text, Word equations, images at most 16 cm wide.
Run from the project folder: python report/build_docx.py. The docx is not committed (*.docx is in .gitignore).
"""
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "Horserace_report_draft.docx"
MAX_EMU = 16 * 360000  # 16 cm in English Metric Units


def tidy(styles, document):
    """Return (styles.xml, document.xml) with page size, font sizes, spacing and image width set."""
    styles = styles.replace('<w:sz w:val="24" />\n        <w:szCs w:val="24" />', '<w:sz w:val="22" />\n        <w:szCs w:val="22" />', 1)
    styles = styles.replace('<w:spacing w:after="180" w:before="180" />', '<w:spacing w:after="100" w:before="60" />')
    for style, size in (("Heading1", 30), ("Heading2", 26), ("Heading3", 23)):
        block = re.search(rf'<w:style [^>]*w:styleId="{style}".*?</w:style>', styles, re.DOTALL).group(0)
        new = re.sub(r'<w:sz w:val="\d+" />', f'<w:sz w:val="{size}" />', block)
        new = re.sub(r'<w:szCs w:val="\d+" />', f'<w:szCs w:val="{size}" />', new)
        styles = styles.replace(block, new)
    table_text = ('<w:style w:customStyle="1" w:styleId="TableText" w:type="paragraph"><w:name w:val="Table Text" />'
                  '<w:basedOn w:val="Normal" /><w:qFormat /><w:pPr><w:spacing w:after="10" w:before="10" /></w:pPr>'
                  '<w:rPr><w:sz w:val="18" /><w:szCs w:val="18" /></w:rPr></w:style>')
    styles = styles.replace("</w:styles>", table_text + "</w:styles>")
    document = re.sub(r"<w:tbl>.*?</w:tbl>", lambda m: m.group(0).replace('w:val="Compact"', 'w:val="TableText"'), document, flags=re.DOTALL)
    page = ('<w:pgSz w:w="11906" w:h="16838" /><w:pgMar w:top="1418" w:right="1418" w:bottom="1418" w:left="1418" '
            'w:header="709" w:footer="709" w:gutter="0" />')
    document = document.replace("</w:footnotePr>\n    </w:sectPr>", f"</w:footnotePr>{page}</w:sectPr>")

    def cap(match):
        cx, cy = int(match.group(1)), int(match.group(2))
        if cx > MAX_EMU:
            cx, cy = MAX_EMU, round(cy * MAX_EMU / cx)
        return f'{match.group(0)[:match.start(1) - match.start(0)]}{cx}" cy="{cy}"'
    for tag in ("wp:extent", "a:ext"):
        document = re.sub(rf'(?<=<{tag} cx=")(\d+)" cy="(\d+)"', cap, document)
    return styles, document


def main():
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "raw.docx"
        subprocess.run(["pandoc", "draft.md", "-f", "markdown+tex_math_dollars", "-o", str(raw), "--resource-path=."], cwd=HERE, check=True)
        with zipfile.ZipFile(raw) as src:
            files = {name: src.read(name) for name in src.namelist()}
        styles, document = tidy(files["word/styles.xml"].decode(), files["word/document.xml"].decode())
        files["word/styles.xml"], files["word/document.xml"] = styles.encode(), document.encode()
        with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as dst:
            for name, data in files.items():
                dst.writestr(name, data)
    print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB); pandoc at {shutil.which('pandoc')}")


if __name__ == "__main__":
    main()
