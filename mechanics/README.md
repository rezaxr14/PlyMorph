# Reconstructed linear membrane solver

Install NumPy and SciPy. Run python mechanics/benchmark.py and
python mechanics/test_membrane.py from the repository root.

The solver uses two translational degrees of freedom per node, four
integration points per element, symmetric laminates and centroid stress
checks. It reads the original mesh and ply counts for the four archived
aligned decks. The full folder represents single thin. Initial S4R
stiffness is the median force/displacement over 0.01 to 0.1 mm.
The 1.5% test tolerance is a regression guard chosen after observing the
results. It is not an independent validation threshold.

## First matrix damage

| Layout | Slope error | Whole plate kN | Central 150 mm kN | Paper kN |
|---|---:|---:|---:|---:|
| Single thin | +0.145% | 17.35 | 17.35 | 17.53 |
| Single thick | +0.163% | 17.74 | 21.98 | 22.37 |
| Double | +1.310% | 24.21 | 24.21 | 26.16 |
| Overlap | +0.166% | 17.67 | 22.15 | 22.13 |

The first saved damaged Abaqus frame in both single thick and overlap
contains exactly four matrix-damaged elements, all at the grip corners.
The next frame includes damage near the hole. Sampling cannot determine
the exact onset force. The central window excludes one half-width at
each grip as a post hoc diagnostic. The paper's treatment of grips is
unconfirmed. Retain whole-plate results and do not mask damage in the
constitutive update. Linear fiber onset is not an ultimate-load label.
The original material and mesh definitions are in recovery/server.

## Reproducing linear screening data

Run the following from the repository root with NumPy and SciPy.
The server used Python 3.10.11, NumPy 2.2.6 and SciPy 1.15.3.
The pilot is an independent local run of the first 256 rows.

    python -m unittest discover -s mechanics
    python mechanics/batch.py recovery/reproduced/candidates_v1.npz .venv/pilot --limit 256
    python mechanics/batch.py recovery/reproduced/candidates_v1.npz .venv/linear_v1
    python mechanics/batch.py recovery/reproduced/candidates_v1.npz .venv/refine_v1 --limit 1024 --refine 2
    python mechanics/package_labels.py

The collector can retrieve the two completed batches from the project
server. See label_audit.json and the public dataset card for limitations.
The reported change is 100 times the absolute value of coarse divided
by fine minus one. The mesh doubles the boundary and wing subdivision
counts and approximately doubles the radial count. The patch is
reassigned by element centroid, so this measures both discretization
and patch representation sensitivity. Quarter symmetry requires balanced
plies and both reflection symmetries. The hole boundary is polygonal.
