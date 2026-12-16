"""Final raporu bölüm dosyalarından birleştirir (Kişi 4).

    python report/build_report.py          (repo kökünden)

report/sections/*.md dosyalarını sırayla birleştirip report/Team17_FinalReport.md yazar,
kaynakçayı REFERENCES.md'den ekler ve kalan "TODO (Kişi N)" satırlarını kişi kişi listeler.
pandoc kuruluysa ayrıca .docx üretir (Word / Google Docs'ta açılıp PDF'e çevrilebilir).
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


def references():
    text = (ROOT / "REFERENCES.md").read_text(encoding="utf-8")
    body = text.split("\n", 1)[1]
    body = re.sub(r"^The Project Card uses.*\n", "", body, flags=re.M)
    return "## References\n" + body.replace("## Dataset licences", "### Dataset licences")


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
        subprocess.run(["pandoc", OUT.name, "-o", docx.name, "--resource-path", "."], cwd=HERE, check=True)
        print(f"yazıldı: {docx.relative_to(ROOT)}")
    else:
        print("pandoc yok: .docx üretilmedi (md dosyası yeterli)")
    if todos:
        print("\nKalan işler:")
        for owner in sorted(todos):
            print(f"  {owner}: {', '.join(todos[owner])}")
    else:
        print("\nKalan iş yok: rapor tamam.")
    return todos


if __name__ == "__main__":
    sys.exit(0 if build() is not None else 1)
