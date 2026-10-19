# Provenance and exclusions

This starter was created on 2026-10-19 from the user's requested change in
direction after reviewing the local SeqCredit project. The previous work
informed the product problem and the need to separate evidence from decisions.

The active application's source, tests, documentation, fabricated data generator
and report templates are new implementations for this scope. At the user's
explicit request, `reference/` also includes copies of both original source
instances, supporting metadata and tests. The existing real-data presentation
app source is included as well. No old dependency environment is bundled.

`reference/SNAPSHOT_MANIFEST.json` records origin, SHA-256 and transformation
for each archived file. Python modules and supporting files are byte-identical
copies. Notebook snapshots preserve code cells while removing output payloads,
execution counts, metadata, attachments and non-code cells. They are stored in
`notebook_source/` to distinguish them from executed research evidence.

## Deliberately excluded

- Real financial data, including the small Telecel sample and hashed IDs.
- Trained models, pickle/joblib artifacts, neural-network weights and caches.
- Executed notebook output payloads, raw transaction CSVs, saved benchmark CSVs
  and model artifacts. Archived source/docs may contain historical metrics and
  assertions; they remain reference material, not claims about the new app.
- Old papers, reviewer PDFs, publication backups and third-party templates.
- Git history, remote configuration, credentials, local secrets and environments.

The fabricated data uses deterministic seed 42. Its identifiers begin with
`DEMO_`; its records were generated without reading or fitting any real source
data. It is not calibrated to reproduce the old project's predictive metrics.
The generated example reports use only these fabricated transactions.

The root MIT license applies to newly created starter files, not as a replacement
for the original reference files' notices. Original LICENSE/notice files are
preserved alongside the reference sources. Streamlit, pandas and
their transitive dependencies retain their own licenses; package installation
does not transfer those licenses to the project owner. Add final organization
and author attribution when preparing the new repository for distribution.
