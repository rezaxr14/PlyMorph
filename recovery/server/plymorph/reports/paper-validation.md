# Kaya–Sönmez table validation and Abaqus pilot

**Date:** 2026-12-11  
**Source:** Kaya & Sönmez, “Optimum local reinforcements for maximum strength of composite plates with a cutout,” *Structural and Multidisciplinary Optimization* 68:128 (2025), [DOI 10.1007/s00158-025-04041-8](https://doi.org/10.1007/s00158-025-04041-8). Page numbers below refer to the supplied 20-page PDF.

## Scope and status

I checked the handoff transcriptions against the source PDF and recomputed the displayed arithmetic for source Tables 2 and 4 (handoff A2/A4) and Tables 5 and 6 (handoff A5/A6). The calculation script and machine-readable results are [validate_paper_tables.py](../scripts/validate_paper_tables.py) and [table_arithmetic.json](../artifacts/paper_validation/table_arithmetic.json).

This is arithmetic validation of published tables, not a rerun of the paper's Puck progressive-failure analyses or optimization. The available Abaqus work is a separate elastic pilot; it does not validate FPF, ultimate failure, or reinforcement ranking.

## Published validation tables

- **Table 2 / handoff A2, PDF p. 9:** all six layup/material test and prediction values and all six integer error labels transcribe correctly. Recomputing `(prediction / experiment − 1) × 100` gives −0.915%, −2.703%, −2.222%, +1.993%, −8.457%, and −9.213%; each rounds to the paper's displayed −1%, −3%, −2%, +2%, −8%, and −9%. MAE is 4.25% from the printed MPa values (4.17% if averaging the paper's rounded integer errors); maximum absolute error is 9.21%. These are consistent with the paper's rounded summary.
- **Table 4 / handoff A4, PDF p. 10:** all thin/thick FPF and ultimate loads transcribe correctly. Recomputed errors are +13.187%, −5.923%, −4.430%, and +0.561%, rounding to the printed +13%, −6%, −4%, and +1%.

## Reinforcement comparisons

- **Table 5 / handoff A5, PDF pp. 16–17:** dimensions, layups, loads, and reported mass values transcribe correctly. Recomputing added mass from the printed dimensions using 12 base plies over the net plate area `200×50 − π×10² mm²` gives 6.838%, 13.627%, 16.167%, and 11.572%; these round to the printed 6.8%, 13.6%, 16.2%, and 11.6%. The side strips are tangent to the hole, so no hole area is subtracted from those two strips. Using the paper's displayed mass and loads in its weights (0.30/0.25/0.45) reproduces objectives 0.761632, 0.663558, 0.634066, and 0.659051, matching the printed 0.762, 0.664, 0.634, and 0.659. Ultimate gain ratios recompute as 1.60914, 2.29431, 2.53965, and 2.29291, matching the printed 1.609, 2.294, 2.540, and 2.293. Ranking is double sides > single thick ≈ overlapping > single thin.
- **Table 6 / handoff A6, PDF p. 18:** all printed dimensions and loads transcribe correctly. Recomputed ultimate gains from the displayed loads match the paper's rounded 128.0%, 147.3%, and 124.6%. Matrix first-ply gains from displayed loads are +94.79%, +119.50%, and +92.67%, around 0.17–0.21 percentage points above the reported +94.6%, +119.3%, and +92.5%; the small offsets are consistent with source values being rounded before transcription.
- **A6 mass discrepancy:** the first two Table 6 masses recompute from rounded dimensions to 13.531% and 14.653%, matching 13.5% and 14.7%. The two-overlap dimensions (47.87×47.96 mm and 42.72×36.16 mm, four added plies per patch) recompute to **11.055%**, not the printed **10.8%**: +0.255 percentage points. The dimensions are printed to 0.01 mm, so display rounding cannot explain this gap under the stated handoff mass formula. The source does not provide enough detail to resolve whether this is a source-table arithmetic/convention issue or an unreported geometric detail. Keep the published 10.8% labeled as reported and flag this discrepancy; do not silently substitute the recomputed value.

## Abaqus work actually supported

The completed thin, unreinforced open-hole Abaqus/Standard elastic pilot files have been copied into [abaqus-elastic-pilot](../artifacts/abaqus-elastic-pilot/): input deck, `.dat`, `.sta`, and `abaqus.log`. The `.sta` says the analysis completed successfully; the `.dat` reports a total right-grip reaction of **1,859 N** for **0.1 mm** imposed displacement. The input deck documents pilot assumptions, including `G13 = G23 = G12` and out-of-plane constraints.

I also launched `scripts/Run-OpenHoleElastic.ps1 -Rings 24 -Cpus 2` from the resolved remote Desktop project at `C:\Users\user\Desktop\plymorph`. The launcher returned exit code 0, and Abaqus/Standard 2021 reported “THE ANALYSIS HAS COMPLETED SUCCESSFULLY.” Its original run directory is `C:\Users\user\Desktop\plymorph\scripts\runs\open-hole-20261212-001941-cb84c29a`; the `.inp`, `.dat`, `.sta`, and `abaqus.log` are also retained in [desktop-launcher-run](../artifacts/abaqus-elastic-pilot/desktop-launcher-run/).

This is a single linear-elastic run and is not a match target for the paper's damage progression or ultimate loads. The handoff reports stock Abaqus/Standard verification PASS and an Abaqus user-subroutine verification startup failure. Although standalone `ifx` is available, that does not establish a working Abaqus/Fortran user-subroutine toolchain. No nonlinear progressive-failure or reinforcement comparison result was produced here; the full-fidelity solver path remains blocked until the subroutine/compiler setup is resolved and independently checked.

## Reproduction

From `C:\Users\User\Desktop\plymorph`, run:

```powershell
python scripts\validate_paper_tables.py
```

The script writes `artifacts\paper_validation\table_arithmetic.json`. It uses only Python's standard library. It logs no credentials and does not connect to the server.
