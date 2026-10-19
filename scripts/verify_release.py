"""Verify checksums and run the new app's suite from a fresh ZIP extraction."""

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    archive = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT.parent / f"{ROOT.name}.zip"
    with ZipFile(archive) as handle:
        assert handle.testzip() is None
        names = handle.namelist()
        roots = {name.split("/")[0] for name in names}
        assert len(roots) == 1
        prefix = next(iter(roots))
        assert all(not name.startswith(("/", "\\")) and ".." not in Path(name).parts for name in names)
        manifest = handle.read(f"{prefix}/MANIFEST.sha256").decode("utf-8")
        expected = {f"{prefix}/MANIFEST.sha256"}
        for line in manifest.splitlines():
            digest, relative = line.split("  ", 1)
            name = f"{prefix}/{relative}"
            assert hashlib.sha256(handle.read(name)).hexdigest() == digest, name
            expected.add(name)
        assert set(names) == expected
        assert all(not any(part in {".git", ".venv", "__pycache__", "uploads", "artifacts", "models"} for part in Path(name).parts) for name in names)
        snapshot = json.loads(handle.read(f"{prefix}/reference/SNAPSHOT_MANIFEST.json"))
        for item in snapshot["files"]:
            content = handle.read(f"{prefix}/{item['packaged']}")
            assert hashlib.sha256(content).hexdigest() == item["sha256"]
            if item["packaged"].endswith(".ipynb"):
                notebook = json.loads(content)
                assert all(cell["cell_type"] == "code" and not cell["outputs"] and cell["execution_count"] is None and not cell["metadata"] for cell in notebook["cells"])
        with tempfile.TemporaryDirectory(prefix="sme-insight-release-") as temporary:
            handle.extractall(temporary)
            result = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
                                    cwd=Path(temporary) / prefix, capture_output=True, text=True)
            print(result.stdout)
            print(result.stderr)
            if result.returncode:
                raise SystemExit(result.returncode)
    expected_hash = archive.with_suffix(".zip.sha256").read_text(encoding="utf-8").split()[0]
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == expected_hash
    print(f"Verified manifest, reference snapshots, notebook stripping and extracted-app tests: {archive}")


if __name__ == "__main__":
    main()
