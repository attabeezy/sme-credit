"""Capture both original source trees without data, model artifacts or outputs.

Only needed to refresh the reference snapshot from the original workspace.
The normal application and release packager do not require those repositories.
"""

import ast
import csv
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parent


def main() -> None:
    records, inventory = [], []
    for name in ("seqcredit-model", "seqcredit-model-real"):
        original = WORKSPACE / name
        target = ROOT / "reference" / name
        patterns = ["src/**/*.py", "src/*.json", "tests/**/*.py", "app/src/**/*.py", "app/tests/**/*.py"]
        paths = set()
        for pattern in patterns:
            paths.update(original.glob(pattern))
        supporting = ["README.md", "AGENTS.md", "CLAUDE.md", "LICENSE", "LICENSE.md", ".gitignore",
                      "pyproject.toml", "requirements.txt", "uv.lock", "streamlit_app.py",
                      "docs/PROJECT.md", "docs/DATACARD.md", "docs/RESEARCH_DIRECTION.md",
                      "docs/research.md", "docs/evidence-ledger.md", "app/README.md", "app/TODO.md",
                      "app/pyproject.toml", "app/requirements.txt", "app/run_streamlit.ps1"]
        paths.update(original / item for item in supporting if (original / item).is_file())
        for path in sorted(paths):
            if "__pycache__" in path.parts or path.is_symlink():
                continue
            relative = path.relative_to(original)
            destination = target / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, destination)
            content = path.read_bytes()
            records.append({"original": f"{name}/{relative.as_posix()}",
                            "packaged": destination.relative_to(ROOT).as_posix(),
                            "sha256": hashlib.sha256(content).hexdigest(), "transform": "byte-identical copy"})
        for path in sorted((original / "notebooks").glob("*.ipynb")):
            notebook = json.loads(path.read_text(encoding="utf-8"))
            cells = []
            for index, cell in enumerate(notebook.get("cells", [])):
                if cell.get("cell_type") == "code":
                    cells.append({"cell_type": "code", "execution_count": None,
                                  "id": f"source-cell-{index}", "metadata": {},
                                  "outputs": [], "source": cell.get("source", [])})
            clean = {"cells": cells, "metadata": {}, "nbformat": 4, "nbformat_minor": 5}
            destination = target / "notebook_source" / path.name
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(json.dumps(clean, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
            records.append({"original": f"{name}/notebooks/{path.name}",
                            "packaged": destination.relative_to(ROOT).as_posix(),
                            "original_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                            "sha256": hashlib.sha256(destination.read_bytes()).hexdigest(),
                            "transform": "code cells preserved; outputs, execution counts, metadata, attachments and non-code cells omitted"})
        for relative in ("src/seqcredit_model/pipeline.py", "src/seqcredit_model/credit_model.py",
                         "src/seqcredit_model/real_data_pipeline.py", "app/src/seqcredit_mvp/features.py"):
            path = original / relative
            if not path.exists():
                continue
            source = path.read_text(encoding="utf-8")
            lines = source.splitlines()
            tree = ast.parse(source)
            found = set()

            def add(feature, node, stage):
                identity = (feature, node.lineno, stage)
                if identity in found:
                    return
                found.add(identity)
                inventory.append({"instance": name, "stage": stage, "feature_or_template": feature,
                                  "source": f"reference/{name}/{relative}", "line": node.lineno,
                                  "source_excerpt": lines[node.lineno - 1].strip()})

            for node in ast.walk(tree):
                if isinstance(node, ast.Assign):
                    for assignment in node.targets:
                        if isinstance(assignment, ast.Name) and assignment.id in {"user_features", "loan_feats"} and isinstance(node.value, ast.Dict):
                            for key in node.value.keys:
                                if isinstance(key, ast.Constant) and isinstance(key.value, str) and key.value != "user_id":
                                    add(key.value, key, "aggregate dictionary")
                        if isinstance(assignment, ast.Subscript) and isinstance(assignment.value, ast.Name) and assignment.value.id in {"df", "new_features", "loan_feats"}:
                            key = assignment.slice
                            if isinstance(key, ast.Constant) and isinstance(key.value, str):
                                add(key.value, node, "assignment")
                            elif isinstance(key, ast.JoinedStr):
                                add(ast.unparse(key), node, "dynamic assignment template")
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                    if node.func.attr in {"alias", "withColumn"} and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                        add(node.args[0].value, node, "Spark named expression")
                    if node.func.attr == "agg":
                        for keyword in node.keywords:
                            if keyword.arg:
                                add(keyword.arg, node, "named aggregation")
    reference = ROOT / "reference"
    reference.mkdir(exist_ok=True)
    (reference / "SNAPSHOT_MANIFEST.json").write_text(json.dumps({"snapshot_date": "2026-10-19", "files": records}, indent=2) + "\n", encoding="utf-8")
    with (ROOT / "docs" / "FEATURE_INVENTORY.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["instance", "stage", "feature_or_template", "source", "line", "source_excerpt"])
        writer.writeheader()
        writer.writerows(sorted(inventory, key=lambda item: (item["instance"], item["source"], item["line"], item["feature_or_template"])))
    print(f"Captured {len(records)} reference files and {len(inventory)} feature/source entries.")


if __name__ == "__main__":
    main()
