"""Create the compressed course submission without local caches or drafts."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "DS331_Term_Project_Submission.zip"
INCLUDE_ROOTS = ("problem_i", "problem_ii", "common", "gui", "tests", "tools", "docs", "report")
INCLUDE_FILES = ("main.py", "README.md", "requirements.txt", "REVIEW.md", ".gitignore")
EXCLUDED_PARTS = {".git", ".venv", ".deps", "__pycache__", "rendered", "final_preview", "review_render", "source_reference"}
EXCLUDED_FILES = {
    "Problem_II_Car_Dealer_Simulation_Report.docx",
    "Final_Report.pdf",
    "DS331_Final_Report.pdf",
}


def main() -> None:
    """Write the final ZIP with a single project-root directory."""
    files = [ROOT / name for name in INCLUDE_FILES if (ROOT / name).is_file()]
    for directory in INCLUDE_ROOTS:
        base = ROOT / directory
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if not path.is_file() or path.name in EXCLUDED_FILES:
                continue
            relative = path.relative_to(ROOT)
            if any(part in EXCLUDED_PARTS for part in relative.parts):
                continue
            if path.suffix in {".pyc", ".pyo"}:
                continue
            files.append(path)
    with ZipFile(OUTPUT, "w", ZIP_DEFLATED, compresslevel=8) as archive:
        for path in sorted(set(files)):
            archive.write(path, Path("DS331-Project") / path.relative_to(ROOT))
    print(f"Created {OUTPUT} ({len(files)} files, {OUTPUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
