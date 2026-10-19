# Original source instances

Both source instances are preserved so the new project can draw on features
that exist in only one workflow. They are reference snapshots, not the new
app's installed packages.

| Directory | Contents |
|---|---|
| `seqcredit-model/` | Original synthetic source, parameters, tests, metadata, supporting docs and notebook code |
| `seqcredit-model-real/` | Original real-data branch source, including Spark pipeline, synthetic workflow, existing presentation-app source/tests/config, metadata, docs and notebook code |

Full source for the old prediction models is included because the user asked
for both source instances. Their presence does not enable their prediction or
decision-oriented outputs in the new application. The new application imports
only `src/sme_insight/`. Adapt useful descriptive features deliberately.

Notebook snapshots in `notebook_source/` retain original code-cell source but
omit executed outputs, counts, metadata, attachments and non-code cells. They
are not preserved executed evidence and may require Spark/Databricks, magics,
paths or datasets that are unavailable. Raw transaction exports, trained
artifacts, benchmark output files, environments and Git history are excluded.

`SNAPSHOT_MANIFEST.json` lists origins, hashes and transformations. Copied `.py`
and supporting files are byte-identical to the local originals as collected
on 2026-10-19. They may include legacy terminology, absolute paths, cleanup
commands or historical claims; inspect scripts before running them. The old
real-data app's frozen artifacts are not bundled, so it will not score records
as-is. Use the new root application for the runnable demonstration.

Both old repositories install the package name `seqcredit_model`; do not install
both into the same environment. Give each a separate environment when studying
its workflow. The new app uses `sme_insight`, avoiding that collision.

Original notices and LICENSE files are preserved. Archived agent instructions
describe the old research workflows; the root AGENTS.md governs the new
application. See `docs/FEATURE_COMPARISON.md` before combining feature sets.
