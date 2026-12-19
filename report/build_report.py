"""Final raporu bölüm dosyalarından birleştirir (Kişi 4).

    python report/build_report.py          (repo kökünden)

report/sections/*.md dosyalarını sırayla birleştirip report/Team17_FinalReport.md yazar,
kaynakçayı REFERENCES.md'den ekler ve kalan "TODO (Kişi N)" satırlarını kişi kişi listeler.
pandoc kuruluysa ayrıca .docx ve teslim dosyası Team17_FinalReport.pdf üretir
(PDF için xelatex, yoksa LibreOffice gerekir; ikisi de yoksa .docx Word'de PDF'e çevrilir).
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "Team17_FinalReport.md"
TODO = re.compile(r"\*\*TODO \((Kişi \d)[^)]*\):\*\*")
COMMENT = re.compile(r"<!--.*?-->\s*", re.S)
MD = "markdown-implicit_figures+autolink_bare_uris"   # resim altı yazısı metindeki *Figure N.* satırından gelir
LATEX_HEADER = r"\usepackage{xurl}" "\n" r"\usepackage{float}\floatplacement{figure}{H}" "\n"


def references():
    text = (ROOT / "REFERENCES.md").read_text(encoding="utf-8")
    body = text.split("\n", 1)[1]
    body = re.sub(r"^The Project Card uses.*\n", "", body, flags=re.M)
    return "## References\n" + body.replace("## Dataset licences", "### Dataset licences")


def pdf(docx):
    """Teslim dosyası: Team17_FinalReport.pdf (syllabus dosya adı kuralı)."""
    out = OUT.with_suffix(".pdf")
    if shutil.which("xelatex"):
        header = HERE / ".latex_header.tex"
        header.write_text(LATEX_HEADER, encoding="utf-8")
        try:
            subprocess.run(["pandoc", "-f", MD, OUT.name, "-o", out.name, "--resource-path", ".",
                            "--pdf-engine=xelatex", "-H", header.name,
                            "-V", "geometry:margin=2.2cm", "-V", "fontsize=11pt",
                            "-V", "mainfont=DejaVu Serif", "-V", "monofont=DejaVu Sans Mono",
                            "-V", "colorlinks=true"],
                           cwd=HERE, check=True, stderr=subprocess.DEVNULL)
        finally:
            header.unlink(missing_ok=True)
    elif shutil.which("soffice"):
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf", docx.name], cwd=HERE,
                       check=True, stdout=subprocess.DEVNULL)
    else:
        print("xelatex/LibreOffice yok: PDF için .docx dosyasını Word'de PDF olarak kaydedin")
        return
    print(f"yazıldı: {out.relative_to(ROOT)}")


def build():
    parts, todos = [], {}
    for path in sorted((HERE / "sections").glob("*.md")):
        text = path.read_text(encoding="utf-8")
        if path.name.endswith("_references.md"):
            text = references()
        for owner in TODO.findall(text):
            todos.setdefault(owner, []).append(path.name)
        parts.append(COMMENT.sub("", text).strip())
    OUT.write_text("\n\n".join(parts) + "\n", encoding="utf-8")
    print(f"yazıldı: {OUT.relative_to(ROOT)}")
    if shutil.which("pandoc"):
        docx = OUT.with_suffix(".docx")
        subprocess.run(["pandoc", "-f", MD, OUT.name, "-o", docx.name, "--resource-path", "."],
                       cwd=HERE, check=True)
        print(f"yazıldı: {docx.relative_to(ROOT)}")
        pdf(docx)
    else:
        print("pandoc yok: .docx/.pdf üretilmedi (md dosyası yeterli)")
    if todos:
        print("\nKalan işler:")
        for owner in sorted(todos):
            print(f"  {owner}: {', '.join(todos[owner])}")
    else:
        print("\nKalan iş yok: rapor tamam.")
    return todos


if __name__ == "__main__":
    sys.exit(0 if build() is not None else 1)
