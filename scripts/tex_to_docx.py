"""Dev-only helper: turn the LaTeX report into report/Report.docx with pandoc.

The .tex file is only read. A pandoc-friendly copy is written to a temp folder and converted from there.
Run from any folder: python scripts/tex_to_docx.py [--keep copy.tex]
"""

import argparse
import os
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEX = ROOT / "report" / "FIN41660_UCD_Group_Project_Report.tex"
BIB = ROOT / "report" / "references.bib"
CSL = ROOT / "report" / "apa.csl"
OUT = ROOT / "report" / "Report.docx"
PREAMBLE = r"""\documentclass{book}
\usepackage{amsmath,amssymb,graphicx,booktabs,listings,hyperref}
"""


def find_pandoc():
    """Return the pandoc program, also looking in the folder where winget installs it on Windows."""
    local = Path(os.environ.get("LOCALAPPDATA", "")) / "Pandoc" / "pandoc.exe"
    found = shutil.which("pandoc") or (str(local) if local.exists() else None)
    if not found:
        raise SystemExit("pandoc not found: see https://pandoc.org/installing.html")
    return found


def braces(text, start):
    """Return (content, end) of the {...} group that opens at text[start]; end is the index after it."""
    depth = 0
    for i in range(start, len(text)):
        if text[i] in "{}" and text[i - 1] != "\\":
            depth += 1 if text[i] == "{" else -1
            if depth == 0:
                return text[start + 1 : i], i + 1
    raise ValueError(f"unbalanced braces near: {text[start:start + 60]}")


def replace_command(text, name, n_args, make):
    """Replace every \\name{..}{..} that has n_args arguments with make(*arguments)."""
    out, pos = [], 0
    for m in re.finditer(r"\\" + name + r"(?=\{)", text):
        if m.start() < pos:
            continue
        args, end = [], m.end()
        for _ in range(n_args):
            arg, end = braces(text, end)
            args.append(arg)
        out += [text[pos : m.start()], make(*args)]
        pos = end
    return "".join(out) + text[pos:]


def expand_figures(text):
    """Write each \\includeprojectfig as a normal figure with the same caption and label."""

    def figure(file, width, caption):
        return (
            f"\\begin{{figure}}\n\\centering\n\\includegraphics[width={width}\\textwidth]{{out/figures/{file}}}\n"
            f"\\caption{{{caption}}}\n\\label{{fig:{file}}}\n\\end{{figure}}\n"
        )

    return replace_command(text, "includeprojectfig", 3, figure)


def expand_acronyms(text, preamble):
    """Spell out each acronym on first use; return the text and the list of acronyms used (as in the PDF)."""
    forms = {k: (s, long) for k, s, long in re.findall(r"\\newacronym\{(.+?)\}\{(.+?)\}\{(.+)\}", preamble)}
    used = set()

    def expand(key):
        short, long = forms[key]
        if key in used:
            return short
        used.add(key)
        return f"{long} ({short})"

    text = replace_command(text, "gls", 1, expand)
    rows = "\n".join(f"{s} & {long} \\\\" for s, long in sorted(forms[k] for k in used))
    title = r"\chapter*{List of Acronyms and Abbreviations}"
    table = f"{title}\n\\begin{{tabular}}{{ll}}\n\\toprule\nAcronym & Meaning \\\\\n\\midrule\n{rows}\n\\bottomrule\n\\end{{tabular}}\n"
    return re.sub(r"\\printglossary\[.*?\]", lambda _: table, text)


def simplify_tables(text):
    """Turn tabularx into tabular with plain l, c and r columns (X becomes l, or r if it was right-aligned)."""

    def begin(_width, spec):
        spec = re.sub(r"\*\{(\d+)\}\{(.*)\}", lambda m: m[2] * int(m[1]), spec)
        spec = re.sub(r">\{\\raggedleft\\arraybackslash\}X", "r", spec)
        spec = re.sub(r">\{\\raggedright\\arraybackslash\}X|X", "l", spec)
        return f"\\begin{{tabular}}{{{spec.replace(' ', '')}}}"

    text = text.replace(r"\begin{tabularx}", r"\begintabularx").replace(r"\end{tabularx}", r"\end{tabular}")
    text = replace_command(text, "begintabularx", 2, begin)
    return re.sub(r"\\rule\{5cm\}\{0\.4pt\}", lambda _: r"\_" * 24, text)


def simplify_layout(text):
    """Drop print-only commands, and write number-only maths such as $2,746$ as ordinary text."""
    text = re.sub(r"\\begin\{titlepage\}.*?\\end\{titlepage\}", lambda _: r"\maketitle", text, flags=re.DOTALL)
    text = re.sub(r"\\needspace\{[^}]*\}|\\vspace\*?\{[^}]*\}|\\setstretch\{[^}]*\}|\\addcontentsline(\{[^}]*\}){3}", "", text)
    text = re.sub(
        r"\\(nopagebreak|footnotesize|scriptsize|begingroup|endgroup|clearpage|medskip|frontmatter|mainmatter)\b", "", text
    )
    text = re.sub(r"\\begin\{minipage\}\{\\textwidth\}|\\end\{minipage\}", "", text)
    text = re.sub(r"\\\\\[[\d.]+cm\]", lambda _: "\\\\", text)
    text = replace_command(text, "paragraph", 1, lambda title: f"\n\n\\textbf{{{title}}}")

    def plain(m):
        number = re.fullmatch(r"([+-]?)((?:\\\$)?\d[\d.,]*(?:\\%)?)", m[1])
        return number[1].replace("-", "\u2212") + number[2] if number else m[0]

    return re.sub(r"(?<!\\)\$((?:\\.|[^$\\])+)\$", plain, text)


def number_equations(body, chapter, count):
    """Add the printed number, e.g. (2.1), to each line of one equation or align; return (body, count)."""
    lines = re.split(r"\\\\", body)
    for i, line in enumerate(lines):
        count += 1
        lines[i] = f"{line.rstrip()} \\qquad ({chapter}.{count})\n"
    return "\\\\".join(lines), count


def number_everything(text):
    """Number figures, tables and equations by chapter as the book class does, and resolve every \\ref.

    Appendix headings are lettered by hand because pandoc would continue with 7, 8.
    """
    token = re.compile(
        r"\\(?P<head>chapter|section)\{|\\appendix\b|\\begin\{(?P<env>figure|table)\}(?:\[H\])?"
        r"|\\caption\{|\\label\{(?P<label>[^}]+)\}|\\begin\{(?P<eq>equation|align)\}(?P<body>.*?)\\end\{(?P=eq)\}",
        re.DOTALL,
    )
    count = dict.fromkeys(("chapter", "section", "figure", "table", "equation"), 0)
    labels, current, env, appendix = {}, "", "", False

    def chapter_name():
        return chr(64 + count["chapter"]) if appendix else str(count["chapter"])

    def visit(m):
        nonlocal current, env, appendix
        if m[0] == r"\appendix":
            appendix, count["chapter"] = True, 0
            return ""
        if m["head"]:
            count[m["head"]] += 1
            if m["head"] == "chapter":
                count.update(section=0, figure=0, table=0, equation=0)
            current = chapter_name() + (f".{count['section']}" if m["head"] == "section" else "")
            prefix = "Appendix " if m["head"] == "chapter" else ""
            return f"\\{m['head']}*{{{prefix}{current} " if appendix else m[0]
        if m["env"]:
            env = m["env"]
            return f"\\begin{{{env}}}"
        if m["label"]:
            labels[m["label"]] = current
            return ""
        if m["eq"]:
            body, count["equation"] = number_equations(m["body"], chapter_name(), count["equation"])
            return f"\\begin{{{m['eq']}*}}{body}\\end{{{m['eq']}*}}"
        count[env] += 1
        current = f"{chapter_name()}.{count[env]}"
        return f"\\caption{{\\textbf{{{env.capitalize()} {current}.}} "

    text = token.sub(visit, text)
    return re.sub(r"\\ref\{([^}]+)\}", lambda m: labels[m[1]], text), labels


def make_copy(source):
    """Return the pandoc-friendly LaTeX and the label numbers; code listings are passed through untouched."""
    preamble, body = source.split(r"\begin{document}", 1)
    title = re.search(r"^% Title: (.+)$", preamble, re.MULTILINE)[1].strip()
    people = re.findall(r"\\textbf\{([^}]+)\} & \((Student ID: \d+)\)", body)
    listings = []

    def stash(m):
        listings.append(m[0])
        return f"LISTINGPLACEHOLDER{len(listings) - 1}END"

    body = re.sub(r"\\begin\{lstlisting\}.*?\\end\{lstlisting\}", stash, body, flags=re.DOTALL)
    body = re.sub(r"(?m)^\s*%.*\n", "", body)
    body = expand_acronyms(expand_figures(body), preamble)
    body, labels = number_everything(simplify_layout(simplify_tables(body)))
    body = re.sub(r"\\printbibliography\[.*?\]", lambda _: "\\chapter*{References}\n\nREFERENCESHERE\n", body, flags=re.DOTALL)
    body = re.sub(r"LISTINGPLACEHOLDER(\d+)END", lambda m: "\n" + listings[int(m[1])] + "\n", body)
    authors = " \\and ".join(f"{name} ({student_id})" for name, student_id in people)
    head = f"{PREAMBLE}\\title{{{title}}}\n\\author{{{authors}}}\n\\date{{18 December 2026}}\n"
    return head + "\\begin{document}" + body, labels


def restyle(styles):
    """Edit Word's styles: 8 pt table text, 9 pt prompts, centred figures, inline code as large as its surroundings."""

    def size(half_points):
        return f'<w:rPr><w:sz w:val="{half_points}"/><w:szCs w:val="{half_points}"/></w:rPr>'

    extra = {"Compact": size(16), "Figure": '<w:pPr><w:jc w:val="center"/></w:pPr>'}
    for style, xml in extra.items():
        pattern = rf'(<w:style [^>]*w:styleId="{style}".*?)(</w:style>)'
        styles, found = re.subn(pattern, rf"\1{xml}\2", styles, count=1, flags=re.DOTALL)
        if not found:
            raise SystemExit(f"pandoc's Word template has no style called {style}")
    code = (
        '<w:style w:type="paragraph" w:customStyle="1" w:styleId="SourceCode"><w:name w:val="Source Code"/>'
        f'<w:basedOn w:val="Normal"/>{size(18)}</w:style>'
    )
    styles = styles.replace("</w:styles>", code + "</w:styles>")
    pattern = r'(w:styleId="VerbatimChar".*?)<w:sz [^>]*/>'
    return re.sub(pattern, r"\1", styles, count=1, flags=re.DOTALL)


def make_reference_doc(pandoc, path):
    """Write pandoc's default Word template with A4 pages, narrower margins and the styles above."""
    default = subprocess.run([pandoc, "--print-default-data-file", "reference.docx"], check=True, capture_output=True)
    raw = path.with_suffix(".default")
    raw.write_bytes(default.stdout)
    page = (
        '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1247" w:right="1134" w:bottom="1134" '
        'w:left="1361" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr>'
    )
    with zipfile.ZipFile(raw) as old, zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as new:
        for name in old.namelist():
            data = old.read(name).decode("utf-8") if name.endswith(".xml") else old.read(name)
            if name == "word/document.xml":
                data = re.sub(r"<w:sectPr\b[^>]*/>|<w:sectPr\b.*?</w:sectPr>", "", data, flags=re.DOTALL)
                data = data.replace("</w:body>", page + "</w:body>")
            if name == "word/styles.xml":
                data = restyle(data)
            new.writestr(name, data)


REFS_FILTER = """function Para(p)
  if pandoc.utils.stringify(p) == 'REFERENCESHERE' then return pandoc.Div({}, {id = 'refs'}) end
end
"""


def main():
    """Make the copy, run pandoc on it and write report/Report.docx."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keep", type=Path, help="also save the pandoc-friendly copy here, for checking")
    args = parser.parse_args()
    pandoc = find_pandoc()
    copy, _ = make_copy(TEX.read_text(encoding="utf-8"))
    if args.keep:
        args.keep.write_text(copy, encoding="utf-8")
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        (tmp / "copy.tex").write_text(copy, encoding="utf-8")
        (tmp / "refs.lua").write_text(REFS_FILTER, encoding="utf-8")
        make_reference_doc(pandoc, tmp / "reference.docx")
        command = [
            pandoc, str(tmp / "copy.tex"), "-o", str(OUT), f"--lua-filter={tmp / 'refs.lua'}", "--citeproc",
            f"--bibliography={BIB}", f"--resource-path={os.pathsep.join(['.', 'out/figures', 'out/figures/app'])}",
            "--number-sections", "--toc=false", "-M", "lang=en-GB", f"--reference-doc={tmp / 'reference.docx'}",
        ]  # fmt: skip
        if CSL.exists():
            command += ["--csl", str(CSL)]
        subprocess.run(command, check=True, cwd=ROOT)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
