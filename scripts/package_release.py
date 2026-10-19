"""Package this starter using an explicit allowlist and verify every ZIP entry."""

import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
SINGLE_FILES = ["README.md", "AGENTS.md", "LICENSE", ".gitignore", ".gitattributes", "pyproject.toml",
                "requirements.txt", "requirements-tested.txt", ".python-version", "uv.lock",
                "streamlit_app.py", "run.ps1",
                ".streamlit/config.toml", ".github/workflows/tests.yml",
                "sample_data/fabricated_transactions.csv", "sample_data/upload_template.csv",
                "examples/evidence.html", "examples/evidence.json", "docs/FEATURE_INVENTORY.csv",
                "reference/README.md", "reference/SNAPSHOT_MANIFEST.json"]
PATTERNS = ["src/sme_insight/*.py", "tests/test_*.py", "scripts/*.py", "docs/*.md"]


def main() -> None:
    files = {ROOT / relative for relative in SINGLE_FILES}
    for pattern in PATTERNS:
        files.update(ROOT.glob(pattern))
    snapshot = json.loads((ROOT / "reference" / "SNAPSHOT_MANIFEST.json").read_text(encoding="utf-8"))
    for record in snapshot["files"]:
        path = ROOT / record["packaged"]
        if not path.resolve().is_relative_to((ROOT / "reference").resolve()):
            raise RuntimeError("Reference path escapes reference directory.")
        if hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
            raise RuntimeError(f"Reference snapshot changed: {path}")
        files.add(path)
    for path in files:
        if not path.is_file() or path.is_symlink():
            raise RuntimeError(f"Missing or unsafe release input: {path}")
    payloads = {path.relative_to(ROOT).as_posix(): path.read_bytes() for path in sorted(files)}
    manifest = "\n".join(f"{hashlib.sha256(content).hexdigest()}  {name}" for name, content in sorted(payloads.items())) + "\n"
    (ROOT / "MANIFEST.sha256").write_text(manifest, encoding="utf-8", newline="\n")
    payloads["MANIFEST.sha256"] = manifest.encode("utf-8")
    archive = ROOT.parent / f"{ROOT.name}.zip"
    with ZipFile(archive, "w", compression=ZIP_DEFLATED) as handle:
        for relative, content in sorted(payloads.items()):
            handle.writestr(f"{ROOT.name}/{relative}", content)
    with ZipFile(archive) as handle:
        if handle.testzip() is not None:
            raise RuntimeError("ZIP integrity verification failed.")
        expected = {f"{ROOT.name}/{name}" for name in payloads}
        if set(handle.namelist()) != expected:
            raise RuntimeError("Unexpected archive entries.")
        for relative, content in payloads.items():
            if handle.read(f"{ROOT.name}/{relative}") != content:
                raise RuntimeError(f"ZIP content mismatch: {relative}")
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    archive.with_suffix(".zip.sha256").write_text(f"{digest}  {archive.name}\n", encoding="utf-8")
    print(f"Verified {len(payloads)} archive entries: {archive}")
    print(f"Size: {archive.stat().st_size:,} bytes; SHA-256: {digest}")


if __name__ == "__main__":
    main()
