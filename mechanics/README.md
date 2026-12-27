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
