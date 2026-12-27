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

## Linear screening data

The labels directory contains linear_v1.zip (16,384 rows) and
refine_v1.zip (first 1,024 designs with twofold spatial refinement).
Join JSONL rows to candidates_v1.npz by zero-based index and verify
sha256 against the candidate array. Each archive includes checksums and
the solver manifest. Exclude coarse index 2817 from feasible designs
because its mesh mass exceeds budget. Preserve the supplied splits.

The balanced quarter-plate solver returns conditional axial reaction per
mm, first-ply and fiber initiation loads in N under linear extrapolation,
and a central 150 mm first-ply diagnostic. No ultimate loads are included.
Relative to refined results, median absolute changes are 0.057% for
stiffness and 7.49% for first-ply initiation. 722 of 1,024 first-ply
estimates differ by more than 5%. Use these as mesh-specific screening
features only. Local stress convergence remains unresolved.

## Screening checkpoints

screening/screening_v1.zip contains five PyTorch state dictionaries
with normalization statistics and validation records. Extract inside
a screening folder. See mechanics/transformer.py and
mechanics/evaluate_screening.py in the source repository. Verify the
ZIP digest in screening/validation.json before loading. Each member
trained on 5,266 rows and selected its epoch on 623 validation rows.
The validation set was used for model selection. No final test or
out-of-distribution scores are reported. The ensemble predicts only
mesh-specific linear solver outputs. It cannot predict ultimate strength.

## Experimental progressive histories

The experimental directory contains groups of 32 full-plane simulations
in completion order. Each ZIP contains an event manifest and per-design
JSON histories. Join by index and candidate hash. The manifest lists
the planned population, not the membership of an individual ZIP. The
companion JSON records membership, status and checksums. Each history
row gives displacement in mm, reaction in N and the number of irreversible
orientation-mode flags. Only drop status indicates detection of a first
10% drop. These uniaxial training runs use instantaneous degradation and
are sensitive to mesh and boundary conditions. They are unsuitable as
validated physical strength data. Completion order may bias early samples.
