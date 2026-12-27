---
pretty_name: PlyMorph simulation archive
tags:
- finite-element-analysis
- composite-materials
---
# PlyMorph simulation archive

The abaqus directory preserves server-generated Abaqus output databases.
These include pilots, regressions, failed runs and refinement studies.
An uploaded database is evidence of a run, not a convergence certificate.
In particular, rectangle_check/fine_overlap stopped before completion.
Treat clamped/fixed_single_thin as unverified. Both had stale lock files.
The server uploader publishes checksums.json after the upload passes.

The candidates directory contains a separately regenerated set of 16,384
unlabelled designs. These have no one-to-one relationship to the ODB files.
Do not pair the collections by filename, index or order.

See the [source and verification notes](https://github.com/rezaxr14/PlyMorph/tree/main/recovery)
for schema, reconstruction details and limitations.
