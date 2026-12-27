# PlyMorph recovery notes

This folder contains a transcription of rounded comparison output from the conversation. The previous Git checkout, raw histories and paper source remain missing. Do not use these rows as solver evidence or training data.

The last recorded local commit was 21c3c89. The subsequent exponential comparison had not been committed. The server project was under Desktop\plymorph. Check D:\plymorph-experiments\runs\rectangle_check for the exp_, exphalf_, expquarter_, half_ and quarter_ trials. Baseline aligned cases were archived under D:\plymorph-experiments\archive\runs\aligned with an index in Desktop\plymorph\reports\archive.csv.

The step divisor divides 0.00375 mm. Tail difference is the integrated absolute reaction difference relative to the preceding coarser run over a common interval ending at 3 mm, starting at 2.3440 mm for thick and 2.3253 mm for overlap. Fiber Jaccard is the intersection over union of final damaged element sets. No unique update resolved both post-peak curves. Retain the clamped backward Euler baseline pending verification.

## Verified early snapshot

The early subdirectory now preserves 13 files from the existing Desktop
copy. Run python -B recovery/verify_early.py from the project root to
check the SHA-256 manifest, regenerate Tables 2, 4, 5 and 6 arithmetic,
compare the 24-ring input deck and sum the archived reactions. Regenerated
files go under reproduced. No credentials or installers were copied.

The archived elastic analysis completed with an RF1 sum of 1859.26447 N
and a warning for 608 distorted elements. This is an early elastic pilot.
The later nonlinear checkout, raw trajectories and trained models have
not been recovered. The recorded relaxation CSV remains a transcription.

## Reconstructed nonlinear input decks

Run python -B recovery/verify_decks.py to rebuild 17 Abaqus decks under
reproduced. The three primary 4,032-element decks, the refined thin deck,
two quarter-step decks and two transverse-slip decks match all 64 hex
digits of the recorded SHA-256 values. For the other nine only the first
10 hex digits were available. See reproduced/deck_checks.json.

These are regenerated input decks, not solution data. The historical
backward Euler UMAT hash was
77b65222f3319cb33a8cbfdc285fd24a8aa8a433da1e48e760204976cda741fb.
The exponential variant was
b7d2614d0098360ebff0ca3d8a73a2cd116d53fe751004a9ea31644314286af6.
Recover the corresponding umat.for before attempting replication.

## Server recovery supersedes earlier missing-file notes

SSH restored. The server snapshot includes 1,076 files and 150 summary
files, including partial histories and duplicates. No ODB was copied.
Run python -B recovery/verify_decks.py, python -B recovery/verify_umat.py
and python -B recovery/audit_server.py from the working directory.
All 17 reconstructed decks now match complete server files. Both material
variants match the historical SHA-256 values and corresponding server sources.
Twelve clamped trials reached 3 mm with matching recorded peaks and sampled
fiber counts. See server_audit.json for evidence paths and values.

The saved maps cover 55,552 element/ply pairs versus 62,720 intended for
thick and 60,672 for overlap. The 20-ply zones contain only 16 saved
midpoints. Report flags as sampled and verify full coverage before relying
on absence of damage there. This is a field output limitation. Reaction
histories are independent of these counts. The original local Git history,
AI checkpoints and full manuscript source remain unverified.

## Full section output reruns

Run python recovery/verify_coverage.py. Both 812-row histories agree
with the original aligned runs. All 18 saved frames per case reproduce
the legacy element flags. Including all three points per ply adds no
flagged elements in either mode. Final fiber/matrix element counts are
340/2272 for overlap and 328/2256 for single thick. This checks output
sampling only. It does not establish increment convergence.

## Database backup

The public dataset is https://huggingface.co/datasets/Reza-Nadimi/polymorph.
It includes diagnostic and incomplete experiments. Check solver completion
before use. Run python recovery/remote.py --hub with the local HF_TOKEN in
.env and the configured host to resume. The detached process in
D:/plymorph-experiments/backup checks remote SHA-256 values before skipping
files. Inspect status.json for verified files and errors.

## Rebuilt post-peak analysis

Run python recovery/refinement.py with NumPy and Matplotlib. For each
increment refinement the script integrates the absolute reaction difference
over the union of displacement samples, normalized by the coarser reaction
area. Starts are rounded to the values recorded above. The largest
difference from the historical table is 0.0023 percentage points.

At the finest increment the backward Euler peaks are 44.633 kN for single
thick and 44.287 kN for overlap, 9.26% and 9.91% below the reference.
Switching to exponential relaxation lowers the overlap tail change from
30.80% to 6.26% but raises the single thick change from 5.19% to 30.47%.
Neither update consistently stabilizes both post-peak responses.

![Recomputed response curves](reproduced/refinement.png)
## Replacement candidates

Run python recovery/candidates.py with NumPy. The checked-in NPZ contains
16,384 unique geometry and reinforcement inputs generated with seed 14027.
These are new candidates. They carry no load predictions or Abaqus labels.
Counts use five balanced angle channels (0, 15, 30, 45, 60 degrees) per
face on 36 by 20 cells of pitch 2.5 mm. Hole columns are superellipse
half-axes in mm and exponent. Base ply counts 12 and 16 designate the
paper thin and quasi-isotropic families respectively. Mass is a cell-centre
estimate. The generator checks symmetry, budget, hole exclusion, maximum
pair count and split isolation. Manufacturing checks near cutouts and
continuous-area verification remain pending. Shape holdout takes precedence
over load holdout. Use the stored split before fitting any model.
