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

### Nested subdivision

Run nested.py beside candidates_v1.npz. The archived nested.jsonl contains
the 332 training cases in the first 1,024 candidates. nested_audit.py
retrieves this file from D:/plymorph-experiments/labels and joins it to
both audited archives. In nested_summary.json the three numbers are
median, 95th percentile and maximum absolute percentage changes,
normalized by the second result in each comparison.

Splitting every quadrilateral into four while preserving polygon edges
and ply assignments changes first-ply failure by 6.09% at the median.
On that identical fine mesh, reassigning patches by child centroid
changes it by 0.46% at the median and up to 48.45%. Rebuilding the fine
mesh changes it by a further 0.06% at the median. These absolute changes
are not additive. The first comparison combines improved displacement
resolution with movement of stress sampling points toward boundaries.

## Instantaneous damage reference

Run python mechanics/progressive_pilot.py and the unittest command above.
The full-plane coupon solver assumes uniaxial prescribed displacement.
Repeated plies of the same angle share damage within each element. It
reassembles and factorizes the matrix after each damage update, iterates
the active stress signs, and records equilibrium before and after changes
at fixed displacement. The fixed-increment check reuses each unit solution
until the next state change. The first 10% load drop ends the default run.
The solver returns no ultimate load if it reaches the displacement limit
without a drop. This is an instantaneous, mesh-dependent model without
viscous relaxation or fracture energy regularization.

The 256-element pilot tests the algorithm only. The 8,000-step reference
and event-driven peak differed by 0.016%. Both exceed the thin open-hole
paper peak of 21.44 kN. Do not use this coarse pilot for calibration.

### Aligned mesh comparison

The server ran run_aligned.py with four folders containing the verified
model.inp files from recovery/server/plymorph/runs/aligned. The collector
checks monotone displacement and damage, linear onset and first major drop.
The double-strip run and a local retry using retry_double.py both reached
the ten-iteration sign limit. The latter used eight individual branch
updates after two simultaneous attempts. No peak was accepted for either.

| Case | Paper kN | Archived Abaqus kN | Instantaneous kN |
|---|---:|---:|---:|
| Single thin | 34.50 | 35.147 | 35.296 |
| Single thick | 49.19 | 44.732 | 41.786 |
| Double strips | 54.45 | 51.847 | unresolved |
| Overlap | 49.16 | 44.305 | 41.750 |

The aligned directory contains the complete accepted event traces with
rows [displacement mm, axial reaction N, cumulative flagged orientation
modes]. A repeated displacement means a damage cascade. The shell and
membrane models differ in integration and damage evolution, so these
differences cannot be attributed solely to relaxation. The instantaneous
model is experimental and has not passed the reinforcement benchmarks.

### Integration-point branch correction

The integrated solver chooses tension or compression separately at each
of the four quadrature points used to assemble the stiffness. Irreversible
failure flags remain shared at element level for each repeated orientation.
The centroid stress uses a separate local sign iteration for triggering new
damage. The old formulation used a single centroid branch throughout the
element. Both formulations enforce the same ten-iteration limit.

Run integrated.py double full single_thick overlap in the same working
directory as run_aligned.py. Run python mechanics/check_integrated.py
from the checkout to check the saved histories, or add --fetch to collect
the server files first. The histories end at the first 10% drop and do
not establish convergence through the full post-peak response.

| Case | Peak kN | Paper error | Maximum global sign iterations |
|---|---:|---:|---:|
| Single thin | 35.296 | +2.31% | 3 |
| Single thick | 41.787 | -15.05% | 3 |
| Double strips | 53.607 | -1.55% | 4 |
| Overlap | 41.752 | -15.07% | 3 |

The double-strip failure is resolved for these inputs. The other three
peaks moved less than 2 N. This change cannot explain the thick and
overlap discrepancies. The archived S4R Abaqus results remain separate.

### Grip sensitivity and benchmark interpretation

The base paper specifies a fixed edge and axial motion only on the loaded
edge (PDF page 8). The reinforcement study retains those conditions (PDF
page 15). The clamped comparison above is therefore primary. The paper
does not establish that grip elements were excluded from damage evaluation.

The archived all-point fields show four fiber-damaged elements at the
grip corners in the first saved frame with fiber damage in both cases.
The sliding study removes lateral restraint except at node 2531 to
eliminate translation. The archived shell decks and material routines
match their clamped counterparts apart from those boundary lines.

| Case | Sliding membrane onset kN | Sliding membrane peak kN | Sliding Abaqus peak kN |
|---|---:|---:|---:|
| Single thick | 21.905 | 50.491 | 50.186 |
| Overlap | 22.085 | 50.309 | 50.036 provisional |

The archived sliding overlap run stopped at 2.86525 mm after its first
drop. The single thick shell run completed 3 mm. The new membrane runs
ended at their first 10% drop. Run check_sliding.py to verify. The strong
boundary sensitivity warrants refinement around the clamped corners.
Releasing the grips does not reproduce the paper's stated experiment.

### Clamped grip grading

Run python mechanics/check_grip.py to audit the saved traces. grip.py
changes only the final four axial intervals at each end. Factors in
grip_results/sensitivity.csv scale the end column width and outermost
transverse element height at the grip. The mesh keeps all 4,032 elements,
connectivity, plies, grip constraints and all nodes within 75 mm of
the centre. Eight graded variants reached a first 10% drop.

Single thick peaks span 38.70 to 45.80 kN and overlap peaks span
38.46 to 45.79 kN. The central first-ply estimate varies by less than
0.3 N in each case. Independent changes to axial and transverse spacing
have different effects, so the peak is sensitive to element shape.
These results do not establish a converged strength. Retain the original
mesh as the comparison baseline. A coarser corner chosen by agreement
with the paper would introduce selection bias.

## Screening ensemble and experimental progressive labels

Run transformer.py 14027 14028 14029 14030 14031 beside candidates_v1.npz
and the extracted linear_v1 folder, then run evaluate_screening.py.
The training host used PyTorch 2.14.1 on CPU. A convolutional stem
embeds the symmetric quarter map, hole mask and radial coordinate into
45 spatial tokens. Three attention blocks condition their normalization
and gates on geometry, base family and transverse load. Three learned
queries predict standardized log responses. AdamW trained each member for
30 epochs. The selected checkpoint minimizes mean validation percentage
error across all three outputs. Reloaded predictions were checked against
the saved scores before averaging in physical units.

The four uniaxial pilots in pilot_results use full mirrored meshes.
Run check_pilot.py to verify the histories. event_batch.py extends these
runs to feasible uniaxial training rows only and checks existing files
before resuming. Results are experimental, mesh-dependent simulations.
Only completed first-drop runs with verified histories can be considered
for further research. No nonlinear values enter screening pretraining.

## Fracture-energy sensitivity

The archived Abaqus thin open-hole runs all stopped at the matrix
tension admissibility guard. This includes both 1,650-element increments.
See energy_results/evidence.json for the original message excerpts and
a dated-by-commit snapshot of the new study. Use check_energy.py --fetch
to update the snapshot. An incomplete run has no accepted peak.

The previous law used 0.277 N/mm for both opening and shear when the
matrix transverse stress was nonnegative. mixed.for replaces the matrix
energy ratio by

    R = FI² / (CELENT × (Wnormal / Gnormal + Wshear / Gshear))

where Wnormal = σ22²/(2 Q22) and Wshear = τ12²/(2 G12). The ratio is
frozen at initiation. This linear interaction is a modeling assumption.
The guard R > 1 remains active. No length clipping or energy inflation
is used. Fiber evolution and the inherited, unverified compressive input
of 0.5 N/mm are unchanged. The residual stiffness and simultaneous mode
coupling preclude inferring general mixed-mode dissipation from a pure
shear test.

The IM7/8552 ply toughnesses 81.5, 106.3, 0.277 and 0.788 N/mm are from
[NASA, Material Properties – IM7-8552, slide 10](https://ntrs.nasa.gov/api/citations/20200003456/downloads/20200003456.pdf#page=10).
These are proxy parameters. The original benchmark strengths and
elastic moduli are retained, so the study cannot calibrate the actual
material. The driver integrates monotone shear work and subtracts final
stored energy at lengths 0.25, 0.50 and 0.75 mm. All three tests recover
0.788 N/mm to within 0.001% before launching each solver job.

On the Windows server, place run_mixed.ps1, mixed.for and shear.for in
a fresh D-drive study folder. The launcher uses the historical desktop
project's run and extraction commands and the energy_unit compiler stub.
It refuses to reuse an existing case directory. Its case names designate
the archived input decks, including the half-increment control.

## Inverse screening and incremental archives

inverse_screen.py generates five independent pools of 128 smooth random
score fields for the 10 mm circular opening, 12-ply baseline, zero
transverse load and a 15% mass cap. Projection occupies complete mirrored
5 mm blocks outside the cutout, restricts a second pair to blocks with
a surrounding first layer, and uses a conservative rectangular cutout
for budgeting. These constraints define a restricted search space and
do not certify manufacturing feasibility.

The transformer ranks the candidates by linear first-ply onset. The best
of its top eight after direct evaluation was the best of the full pool
in all five seeds. Top-eight recall ranged from 5/8 to 6/8. This is a
finite-pool screening check. It does not establish global optimality or
ultimate strength. Run check_inverse.py to regenerate the 640 maps,
verify the recorded rankings and recompute the selected loads at two
resolutions. The original run embedded the identical pool function
before it was moved to screen_pool.py. inverse_verify.py runs the five
selected candidates to a first major drop on the screening mesh.

snapshot.py 0 retrieves the first group of 32 completed experimental
histories and checks them against the labels, solver revisions and
candidate hashes. The original progressive.py in this server run is
from cffe60f. The later optional pivot code is absent. The integrated
solver overrides the equilibrium routine. The other source files match
d47481b. Archive membership follows completion order, so early groups
are not representative samples.

## Matched shell verification

Run python mechanics/inverse_shell.py to compare the five checked-in
S4R decks against the mirrored Q4 meshes and per-element ply populations.
The count maps do not encode through-thickness order. For this comparison
the extra balanced pairs are placed in ascending absolute angle after
the base half-stack and mirrored. This follows the recovered aligned
input convention. The shell runs constrain out-of-plane motion and use
the archived relaxed UMAT, clamped grips and all-section output. They
are an independent solver check with a different damage law.

The launcher run_inverse_shell.ps1 operates in a dedicated server folder
and takes the Git revision and SHA-256 digest of the deck manifest.
It verifies all inputs before launching the five cases sequentially.
A runner exit file records process termination, not solver success.
Check the solver exit, final status, reaction history and section counts
before accepting a peak.
