# PlyMorph — technical handoff for independent review

**Snapshot date** 2026-12-30, workstation clock. **Status** Research in progress. The current manuscript is a 12-page working draft. No claim of experimental validation, publication readiness or generally superior reinforcement is justified yet.

- [Earlier frozen evidence and code](https://github.com/rezaxr14/PlyMorph/tree/8047d26a7403fac5615ad1157a6794db11abdbff) · [PDF at that revision](https://github.com/rezaxr14/PlyMorph/blob/8047d26a7403fac5615ad1157a6794db11abdbff/paper/draft.pdf) · [Live repository](https://github.com/rezaxr14/PlyMorph)
- [Public simulation and model archive](https://huggingface.co/datasets/Reza-Nadimi/polymorph) · [Frozen solver database inventory](https://huggingface.co/datasets/Reza-Nadimi/polymorph/tree/aef60926a859317ef2965daa52d693208c32e367)
- Base study as cited in the draft — Kaya and Sonmez (2025), *Optimum local reinforcements for maximum strength of composite plates with a cutout*, [DOI 10.1007/s00158-025-04041-8](https://doi.org/10.1007/s00158-025-04041-8). Source verification for the final manuscript remains open.

This file contains the main evidence and decisions even if repository access changes. Paths refer to the frozen Git revision except for the subsequent coupon update, which accompanies this file. This is a review brief, not a request to execute code or access a private server.

## Decision summary for the reviewer

**Main decision.** Can we trust the simulated strength differences enough to rank new reinforcement layouts? Our current answer is provisional. The pipeline runs from design generation through nonlinear prediction and selected Abaqus checks. The mechanical uncertainty is large compared with the apparent design advantage.

- **Benchmark replication.** Against four published numerical peaks, shell errors range from +1.88% to −9.89%. Single thick and overlap are the largest deficits. Mesh refinement of an independent unreinforced coupon still changes the peak by 11.14% on the last refinement.
- **Prediction.** A nonlinear ensemble reached 1.77% peak error on an internal holdout and 7.56% on five selected shell cases. Different designs and different solvers contribute to that gap. Five selected cases cannot estimate general deployment error.
- **Design claim.** The mean paired gain was 1.92% with a resampling interval spanning zero. The next decision depends on whether the ranking survives changes in discretization, grips and damage evolution. Errors from different comparisons cannot simply be subtracted from the gain.
- **Immediate work.** Test whether regularizing damage evolution stabilizes the measured damage footprint, recover the failed job diagnostics, then run the three controlled shell variants before expanding the expensive training set. SSH timed out during the latest check. Remote execution status remains unverified.
- **How to review.** Sections 3–6 give the evidence, sections 7–9 separate completed work from planned tests and identify the files, and section 10 gives the questions. Please flag any claim that depends on unavailable source data.

## 1. What we want to learn

Can spatially varying, balanced reinforcement around a cutout increase ultimate tensile load over optimized rectangular patches at equal added mass? Can a surrogate and conditional generator find strong feasible designs with fewer expensive progressive analyses? Can the apparent improvement survive changes in mesh, boundary treatment, damage update and solver?

**Current answer.** In a single circular-hole condition, the selected free-form layouts beat their area-matched rectangular references in 15 of 20 membrane comparisons. The mean gain was 3.50% per pair and 1.92% when each distinct area counted equally. The exploratory interval includes zero. The main effect is smaller than several measured numerical sensitivities. A potentially stronger finding is the sensitivity of apparent strength to the grip mesh and the difference between first-ply and ultimate-load objectives. Neither finding has undergone independent experimental confirmation.

**Most consequential gap.** Downstream screening, AI and design search proceeded as exploratory work before the handoff's faithful-baseline gate was passed. This departure matters. The published optimization was not fully replicated, the reinforcement benchmark still has substantial residuals, and the current designs were selected by linear onset. A paper must not present the pilots as successful completion of the original gated study.

## 2. What the numbers mean

| Quantity | Meaning and scope |
|---|---|
| Linear first-ply failure (FPF) | First material index to reach one under elastic scaling. Whole plate unless explicitly marked central gauge. |
| Linear fiber onset | Elastic estimate ignoring prior damage. Not the progressive fiber event or ultimate strength. |
| Progressive membrane peak | Maximum reaction before the first decrease of at least 10% from the running maximum. Numerical stopping convention, not a physical fracture definition. |
| Abaqus shell peak | Corresponding peak from the reaction history. Completion, coverage, and the peak rule are checked separately. A successful job does not prove mesh convergence. |
| Signed error | 100 times (estimate/reference minus one). MAPE averages absolute percentage errors. The reference changes across tables and is stated explicitly. |
| Mass | Added reinforcement relative to base laminate. Nominal grid area, element-centroid mass and continuous manufactured mass can differ. |

Keep three comparisons separate. The four published reinforced layouts are benchmark cases. Five new shortlisted designs have matched Abaqus and membrane results. A different set of 20 search winners and eight rectangular references has membrane results only. Reused seed numbers do not identify identical designs. Use layout hashes and study directories.

## 3. Mechanical model and implementation

The main plate is 200 by 50 mm with a central circular opening of radius 10 mm. The thin base is [0₂/+45₂/−45₂]s, 12 plies at 0.125 mm each. The dataset also includes a 16-ply family. Both grips restrain transverse displacement in the primary reinforced comparison. The right grip imposes axial displacement up to 3 mm. Units are N, mm and MPa.

The lamina uses E1 130 GPa, E2 9 GPa, G12 4.25 GPa and Poisson ratio 0.34. Tensile/compressive strength magnitudes are 2330/1500 MPa longitudinally and 47/235 MPa transversely. In-plane shear strength is 79 MPa. The reference uses a longitudinal stress limit and Puck-type matrix branches A, B and C. Review parameter provenance and failure definitions before publication.

- The Python membrane solver uses bilinear Q4 plane-stress elements, four Gauss points, centroid failure evaluation and a full-plane progressive calculation. The balanced linear screen uses quarter symmetry. The progressive model tracks four irreversible mode flags per element and orientation. It removes 99.9% or 90% of fiber stiffness in tension or compression and 80% of transverse stiffness. Retained shear fractions multiply. It restores equilibrium at the same displacement after a damage event. The 10-iteration branch limit is a numerical guard.
- Separate tensile/compressive branch selection at Gauss points fixed the earlier double-strip branch failure. The other three benchmark peaks moved by less than 2 N. This does not explain the remaining large discrepancies.
- The archived nonlinear shell calculations use S4R elements, geometric nonlinearity, constrained out-of-plane motion and a Fortran UMAT with gradual degradation. Stacking order for new count maps is an assumption. Added pairs were ordered by absolute angle and mirrored. The membrane model cannot distinguish every through-thickness arrangement.
- A separate mixed fracture-energy law was tested on unreinforced specimens. It is not the law that produced the five completed nonlinear shell comparisons or the progressive training labels.

Principal code — mechanics/membrane.py, progressive.py, integrated.py, design.py, inverse_shell.py and mixed.for under mechanics, plus recovery/server/plymorph/runs/aligned/full/umat.for. The actual runs and extracted numerical records take precedence over earlier narrative notes.

## 4. Benchmark evidence and unresolved discrepancies

### Published reinforced numerical peaks

The paper column comes from the base study's Table 5 numerical values. These are not independent physical measurements of the new designs. Shell errors here are approximate, calculated from the displayed rounded kN values.

| Configuration | Paper kN | Shell kN | Shell vs paper | Membrane kN | Membrane vs paper |
|---|---:|---:|---:|---:|---:|
| Single thin | 34.50 | 35.15 | +1.88% | 35.30 | +2.31% |
| Single thick | 49.19 | 44.73 | −9.07% | 41.79 | −15.05% |
| Double strips | 54.45 | 51.85 | −4.78% | 53.61 | −1.55% |
| Overlap | 49.16 | 44.30 | −9.89% | 41.75 | −15.07% |

The peak ordering is broadly reproduced. Agreement in initial stiffness, within 0.145–1.310% of the shells, did not imply agreement in strength. The 1.5% stiffness regression guard was chosen after observing results.

| Layout | Whole-plate linear FPF kN | Central 150 mm FPF kN | Paper FPF kN |
|---|---:|---:|---:|
| Single thin | 17.35 | 17.35 | 17.53 |
| Single thick | 17.74 | 21.98 | 22.37 |
| Double strips | 24.21 | 24.21 | 26.16 |
| Overlap | 17.67 | 22.15 | 22.13 |

For thick and overlap, the first saved matrix and fiber damage occurred at four grip corners. Full section sampling confirmed the earlier element flags in the saved frames. Frame output brackets onset and cannot reveal the exact intervening event. The central gauge is a diagnostic. Excluding grip failure after seeing the result would change the endpoint.

At 4,032 elements, changing end spacing alone moved membrane peaks across 38.70–45.80 kN for thick and 38.46–45.79 kN for overlap. Central onset moved less than 0.3 N. Releasing transverse contraction raised membrane peaks to 50.49 and 50.31 kN and shell peaks to 50.19 and 50.04 kN. The second released shell stopped after the drop at 2.865 mm. The paper specifies restrained grips. The released case is a sensitivity check, not a replacement baseline.

A roughly 4,000-element screen is defensible for cost control. Neither 4,000 nor 6,600 elements guarantees accuracy. Freeze boundary and refinement rules independently of agreement with the published peak. See paper/results.md, mechanics/aligned, mechanics/grip_results and recovery/coverage.

### Verification of the mechanics

- The distorted-element patch test produced maximum strain error 2.67e−15. Free-contraction stiffness and resultants for 8-, 12- and 16-ply examples agreed with classical laminate theory to within 1.5e−15 relative error. For a separate width/diameter 25 plate, the analytical stress concentration was 2.9610. Three graded quarter meshes gave 2.8774, 2.9445 and 2.9572. Finest error was −0.128%. These tests cover elasticity.
- At the matrix compression–shear transition the paper parameters give limiting indices 1.0000 and 1.13685. The consistent alternative solves q(1+q) = 0.30 × 235 / (2 × 79), changing q from 0.25 to 0.33439. Pure strengths and scaling over 1,000 random stresses passed. On five selected membrane designs, onset and peak changed only at floating-point precision. Damage counts can still differ. Seed 731 matrix-compression flags changed from 296 to 288. Do not generalize this insensitivity to other loading regimes.
- The frozen 20-design sample used seed 14027 and only training cases with an accepted event peak. All 20 full 2,000-step calculations reached the 10% drop. All 20 peak differences were below 1%, worst 0.172%. Only 11 of 20 first-ply errors met 0.1%. The original combined gate failed. For every design, the elastic event lay within the grid interval containing first damage. Supplementary onset-only bisection gave 15/20 within tolerance at 4,000 intervals and 20/20 at 8,000, 16,000 and 32,000. Worst errors were 0.149%, 0.0744%, 0.0280% and 0.0218%. No full 8,000-step sweep of these 20 designs is claimed.

Evidence — mechanics/elastic_checks.json, puck_transition.json, puck_results/, step_results/plan.json, report.json, onset_intervals.json and onset_refinement.json under their respective mechanics directories.

### Subsequent coupon update — unreinforced specimens

The first direct refinement study used full-plane circular-hole meshes with 1,600, 6,400 and 25,600 Q4 elements. Doubling each mesh direction also refines the polygonal approximation to the hole. Both specimens used restrained grips and instantaneous membrane degradation. Experimental and published numerical targets below follow the handoff Table A4 transcription. The loads in each cell are first-ply onset / progressive peak, in kN.

| Base | Experiment | Paper model | 1,600 elements | 6,400 elements | 25,600 elements | Finest vs experiment |
|---|---:|---:|---:|---:|---:|---:|
| 12 plies | 10.01 / 22.79 | 11.33 / 21.44 | 12.05 / 26.09 | 10.96 / 22.22 | 10.43 / 19.99 | +4.16% / −12.29% |
| 24 plies | 23.70 / 42.78 | 22.65 / 43.02 | 24.10 / 52.18 | 21.91 / 44.43 | 20.85 / 39.98 | −12.01% / −6.54% |

**Both mesh criteria failed.** Using the finer value as denominator, the first refinement gave 10.00% onset and 17.44% peak differences. The second gave 5.07% and 11.14%. The 6,400-element mesh happened to give closer peaks to these experiments than the 25,600-element mesh. Choosing it by agreement would conceal discretization sensitivity. The 24-ply specimen doubles the orientation counts, so its reactions double exactly at the same displacement in this model. These two runs are a scaling check and do not demonstrate independent thickness physics. The thin 6,400-element case first triggered matrix failure near the hole at 0.589 mm, reached fiber onset at 20.33 kN and peaked at 1.247 mm. A single run per case took about 13 s, 70 s and 653 s at the three resolutions, respectively, in concurrent CPU runs. This is not a formal runtime benchmark. No material parameters were retuned.

**Fixed-boundary control.** Splitting each of the 1,600 thin coupon elements into four while preserving the original polygon produced 10.96035 kN onset and 22.22691 kN peak. The independently remeshed 6,400-element model produced 10.95515 and 22.21659 kN. The peak difference between the fine meshes was 0.0465%, versus a 3.875 kN shift from the coarse model. Changing the polygonal boundary therefore explains little of this first refinement. Stress sampling and progressive localization still need to be separated. See mechanics/nested_coupon.py and mechanics/coupon_results/nested_12.json.

**Shared-damage diagnostic.** We held the 6,400-element nested displacement mesh and polygon fixed. In the shared variants each failure flag is propagated to the four children of a parent for that orientation and mode before re-equilibration. The averaging variant applies the failure indices to area-weighted child centroid stresses in ply axes. See mechanics/shared_coupon.py and the shared_any and shared_mean histories under mechanics/coupon_results.

| Trigger and damage extent | Onset kN | Fiber onset kN | Peak kN | Displacement at peak mm |
|---|---:|---:|---:|---:|
| Child centroid, independent flags | 10.960 | 20.334 | 22.227 | 1.247 |
| Any child centroid, shared flags | 10.960 | 20.273 | 22.546 | 1.442 |
| Mean parent stress, shared flags | 12.012 | 21.896 | 27.441 | 1.678 |

Sharing alone changed the peak by +1.43% but substantially shifted the displacement at peak. Switching the trigger to averaged stress with shared flags changed the peak by +21.71% relative to the any-child case. This is one diagnostic comparison. The two effects interact, and a mesh-defined averaging region is not an independently identified physical length. Do not substitute this variant for the baseline without independent evidence.

**Second fixed-region refinement.** We retained the same 1,600 parent regions and original polygon while increasing the number of child elements per region from four to sixteen. Parent areas were checked after each split. The table compares 6,400 and 25,600 nested elements using the finer result as denominator.

| Trigger | Fine onset kN | Fine peak kN | Onset change | Peak change | Peak displacement change |
|---|---:|---:|---:|---:|---:|
| Any child | 10.368 | 21.701 | 5.71% | 3.89% | 13.37% |
| Mean parent stress | 12.008 | 25.214 | 0.039% | 8.83% | 15.95% |

Averaging stabilized onset but did not stabilize peak. On the union of saved event displacements the first post-update force difference exceeding 5% of the fine peak occurred at 1.083 mm for any child and 1.447 mm for mean stress. Work to the shorter trajectory endpoint differed by less than 1% in each pair, despite much larger differences in peak displacement. This comparison ends at the first major drop of the shorter history. It is not a post-peak energy balance. Both diagnostic rules still fail the 2% peak target. See mechanics/check_shared.py and mechanics/coupon_results/shared_comparison.json.

Evidence in the updated repository — mechanics/coupon_refinement.py, mechanics/check_coupons.py and mechanics/coupon_results/audit.json. All six histories passed the numerical history checks and reached a 10% reaction drop. No convergence claim is made.

### Does stopping at a 10% load drop hide later peaks?

We continued the thin unreinforced membrane histories to 3 mm and checked every shared history entry against the saved run. Separately, we audited five completed Abaqus histories for new reinforced designs. At each recorded point we compared the reaction to the highest reaction so far. This catches a temporary drop followed by a higher peak. Looking only after the global maximum would miss that possibility.

| History | Maximum kN | Reaction at 3 mm, kN | External work to 3 mm, J | Drop thresholds reached |
|---|---:|---:|---:|---|
| Thin, 1,600 elements | 26.092 | 16.134 | 45.173 | 5, 10, 15, 20, 30% |
| Thin, 6,400 elements | 22.217 | 15.180 | 43.251 | 5, 10, 15, 20, 30% |
| Thin, 25,600 elements | 19.990 | 12.314 | 39.384 | 5, 10, 15, 20, 30% |
| Shells 731–735, range | 39.983–45.801 | 13.612–18.042 | 57.186–73.096 | 5, 10, 15, 20, 30, 50% |

Every reached threshold preserved the highest recorded force through 3 mm. Thus the stopping rule cannot explain the peak difference across the three membrane meshes. From 6,400 to 25,600 elements, peak load changed by 11.14% and external work by 9.82%, relative to the finer result. Work is the trapezoidal integral of reaction over displacement and includes stored energy. It cannot be interpreted as fracture energy. The shell cases differ in geometry from the coupons and are a separate check of the reporting rule. See mechanics/check_drops.py and mechanics/coupon_results/drop_audit.json.

![Reaction and cumulative damage flags for three meshes](../mechanics/coupon_results/extended.png)

At peak, displacement fell from 1.589 to 1.247 to 1.104 mm with refinement. Interfiber flags per 100 element-orientation sites at those respective peaks fell from 16.58 to 5.65 to 3.15. At a common 3 mm the corresponding counts were 22.50, 15.96 and 17.57. Each cell has three orientation sites. Positive and negative sign flags count separately. These counts are unweighted and the peaks occur at different displacements, so they cannot establish physical crack area or localization width. Reproduce with mechanics/plot_extended.py.

### Where damage develops across meshes

![Central 54 mm of the 200 mm coupon at matched displacements and mesh-specific events](../mechanics/coupon_results/localization.png)

Each replay matched the archived reaction trajectory and all mode counts across 200, 385 and 1,058 updates respectively. Each entry below measures projected cell area in square millimeters with at least one interfiber flag, counted once per cell. The central 150 mm excludes the outermost 25 mm at each end. The figure zooms further into the hole. The peak and settled drop columns show different states at the same imposed displacement on each mesh.

| Elements | Central at 1 mm | Central at own peak | Central at 1.6 mm | Ends at 1.6 mm | Central at 3 mm |
|---|---:|---:|---:|---:|---:|
| 1,600 | 66.45 | 1,199.10 | 1,255.36 | 75.00 | 1,263.02 |
| 6,400 | 69.90 | 323.39 | 668.90 | 18.75 | 678.22 |
| 25,600 | 65.07 | 156.33 | 459.04 | 9.38 | 624.95 |

The three central footprints are similar at 1 mm before any fiber flags. At 1.6 mm the central footprint is 31% smaller on the fine mesh than on the middle mesh. Only about 4% of the full difference in interfiber area between these two meshes lies in the end zones. All fiber flags remained within the central region. Grip effects on stress redistribution remain possible. The trend also depends on mode and displacement. At 1.6 mm the fine mesh has more projected fiber damage than the middle mesh (137.54 versus 121.56 square millimeters).

These are model footprints. They measure neither physical crack surface nor dissipated energy. Compare the same outputs under a controlled change in the damage law while keeping grips, mesh sequence, strengths and event updates fixed. Preserve the original three histories as controls. Reproduce with mechanics/replay_damage.py and mechanics/localization.py. The archived activation arrays also allow regenerating the figure without rerunning the solver. See mechanics/coupon_results/localization.json for the whole plate, split areas and area-weighted distances of cell centers from the nominal hole edge.

### Five matched shell checks on new designs

These came from five pools of 128 layouts ranked by the linear transformer, followed by eight direct linear evaluations per pool. All candidates were subsequently solved to audit shortlist recall. Every shortlist contained its pool's best computed onset. Only the selected layout from each pool received this shell comparison.

| Seed | Membrane kN | Abaqus kN | Signed error | Maximum artificial/internal energy through peak | Maximum over run |
|---|---:|---:|---:|---:|---:|
| 731 | 42.81 | 45.80 | −6.53% | 0.025% | 16.12% |
| 732 | 40.12 | 43.51 | −7.78% | 0.023% | 15.13% |
| 733 | 39.05 | 40.24 | −2.94% | 0.017% | 12.52% |
| 734 | 40.61 | 43.28 | −6.17% | 0.023% | 8.52% |
| 735 | 38.91 | 39.98 | −2.68% | 0.014% | 9.61% |

All five reached 3 mm and passed reaction, section coverage and damage-count checks. Mean absolute error was 5.22%, median 6.17%, p90 7.28%. All membrane errors were negative. The proposed median threshold is 5%, and five selected designs are too few for the planned verification campaign. Integrated reaction work matched external work within 1e−5 of maximum work. The UMAT does not separately report all damage dissipation. Artificial energy rises sharply after the peak. The descending branches remain provisional.

Three input variants for 731 are ready to complete a two-by-two comparison of S4R versus S4 and original versus halved maximum increment. Only the original S4R baseline is verified. Inspect mechanics/inverse_results/verified/, shell_energy.json and shell_comparison.json in inverse_results, and mechanics/integration_results/shell/.

### Fracture-energy feasibility

A proxy opening toughness of 0.277 N/mm and shear toughness of 0.788 N/mm came from a different material system, IM7/8552, cited in the draft via [NASA record 20200003456](https://ntrs.nasa.gov/citations/20200003456). Compression toughness of 0.5 N/mm is an assumption. These values need material-specific justification.

The mixed-law initiation ratio must exceed one. The 1,650-, 3,300-, 4,000- and 6,600-element cases stopped near 1.224, 1.270, 1.247 and 1.172 mm. The 1,650 half-increment case also terminated near 1.223 mm. A 12,700-element S4 mesh with bounded cell area reached 1.592 mm and 28.609 kN before exiting with an error. None of these terminal reactions is an accepted ultimate load.

The current pure-mode length limits are 2.275 mm for matrix tension, 1.073 mm for shear and 0.164 mm for matrix compression. One millimeter does not ensure admissibility in all directions. The bounded run's smallest stored compression ratio was 1.046 at a grip corner. This is an accepted state. The exact rejected trial and root cause require the server message log. Do not silently clip the ratio, inflate toughness or substitute mesh area for Abaqus characteristic length. See mechanics/energy_results/partial_bounded/, partial_1650_half/ and check_bounded.py.

### Independent mixed-energy coupon pilot

We implemented the constitutive equations of mechanics/mixed.for in mechanics/mixed_coupon.py for the unreinforced thin coupon. This uses undamaged effective stress, the maximum damage across signs in each family and multiplicative shear retention. Each displacement step iterates a secant equilibrium from the last committed damage state until the largest absolute damage update is at most 1e-7. The solver evaluates damage at centroids with square root of cell area as an explicit membrane length convention. Abaqus supplies its own characteristic length. We checked elastic onset against the archived coupon at each resolution. Because the constitutive response, integration of loading steps and treatment of signs change together, differences from the instantaneous baseline cannot be attributed to fracture energy alone.

| Cells | Maximum step mm | Iteration cap | Rejected trial mm | Reason |
|---|---:|---:|---:|---|
| 1,600 | 0.0100 | 100 | 0.8262 | Initiation ratio 0.99878 |
| 1,600 | 0.0050 | 100 | 0.7366 | Iteration limit |
| 1,600 | 0.0025 | 100 | 0.7366 | Iteration limit |
| 1,600 | 0.0050 | 500 | 0.8216 | Initiation ratio 0.99890 |
| 1,600 | 0.0025 | 500 | 0.8191 | Initiation ratio 0.99917 |
| 6,400 | 0.0100 | 100 | 1.4159 | Iteration limit |
| 6,400 | 0.0100 | 500 | 1.4259 | Initiation ratio 0.82159 |

The three coarse energy rejections involve four sites each. The minimum ratio occurred at the same +45 degree site near (2.16, -10.56) mm. Shear dominated the positive transverse branch. At the smallest step the critical length was 1.16719 mm versus a cell length of 1.16816 mm. The excess is small and sensitive to the choice of length and proxy toughness. Step refinement alone did not clear the rejection. This result cannot identify the cause of the separate Abaqus failures. The middle mesh reached the iteration cap with a damage change of 2.97e-6. With the larger cap, the middle run reproduced all 83 accepted points and required 155 updates at the former limit. The next trial rejected four sites. The lowest ratio occurred at a -45 degree site near the free edge (-25.94, 24.38) mm just outside the central square. Its length was 1.531 mm against a critical 1.258 mm. The coarse 0.005 and 0.0025 mm runs required 202 and 175 updates at their old limits. See mechanics/check_mixed_coupon.py for checks of the shared histories, cell geometry and rejection ratios.

An additional diagnostic retains all 3,200 middle-mesh central cells and changes each rectangular arm from 40 to 82 axial columns. This gives 9,760 total cells. The arm length falls to 1.069 mm, below the sampled 1.073 mm positive transverse branch minimum. This choice tests the length constraint and does not ensure compression admissibility. Both this variant and the 25,600-cell pilot are pending. No terminal force is accepted as a peak. See mechanics/coupon_results/mixed_*.json and mechanics/test_mixed_coupon.py.

## 5. Dataset and surrogate evidence

Designs use 36 by 20 cells, 2.5 mm pitch over 90 by 50 mm, with five balanced angle channels at 0, 15, 30, 45 and 60 degrees. The fixed-circle search projects to symmetric 5 mm blocks, at most two pairs per face, with a supported second layer and conservative cutout clearance. This does not prove continuous-area feasibility, ply-drop compliance or manufacturability.

- 16,384 unique regenerated candidates and linear solver labels. One exceeded the mesh mass cap. The original partition includes train, validation, test and out-of-distribution groups. Final test and OOD results are not reported. Exact candidate and code hashes support the audits.
- The first 1,024 candidates were remeshed with roughly twice the resolution per axis. Median absolute changes relative to refined values were 0.057% for stiffness, 7.49% for first-ply onset and 7.51% for linear fiber onset. 722 first-ply changes exceeded 5%. On 332 nested training examples the median onset change was 6.09%. Reassigning patches by child centroid could change an individual result by 48.45%. Screening errors below these levels do not imply physical accuracy.
- 1,774 uniaxial training histories from the experimental membrane solver were audited. 1,773 reached the major drop by 3 mm. Design 15751 remained censored. A separate extension reproduced the original trajectory and found a 33.83 kN peak at 3.206 mm, then the drop at 3.259 mm. This extension was kept out of the original fit.
- Linear screening used a five-member spatial transformer ensemble with a convolutional stem, 45 tokens, conditional modulation, attention and learned output queries. Validation MAPE was 0.375% for stiffness, 2.98% for onset and 2.66% for linear fiber load. The corresponding quadratic ridge errors were 1.30%, 9.61% and 10.26%.
- The nonlinear comparison used only the 1,773 complete training-partition rows. It grouped by both hole half-axes and exponent. Fit, calibration and internal validation held 213/70/70 distinct geometries and 1,084/360/329 designs. Seed 14027 fixed the split. The two nonlinear transformer ensembles each trained three members from scratch for 40 epochs, avoiding reuse of screening checkpoints exposed to low-fidelity results on the internal holdout.

| Internal validation model | Progressive fiber MAPE | Peak MAPE | Peak Spearman |
|---|---:|---:|---:|
| Kernel on geometry and reinforcement moments | 6.39% | 5.86% | 0.948 |
| Linear fiber load times constant fitted ratio | 2.62% | 4.87% | 0.969 |
| Kernel with linear FE features and log ratio | 0.83% | 2.23% | 0.988 |
| Direct spatial transformer | 3.11% | 3.38% | 0.979 |
| Spatial transformer with linear FE and log ratio | 0.61% | 1.77% | 0.990 |

Ratio models still require a linear finite-element solve per candidate. The 90% split-conformal calculation used the 64th smallest of 70 calibration geometry maxima of absolute log error per target. The transformer ratio covered every peak in 62 of 70 validation geometries and every fiber load in 65 of 70. These are group-level empirical results.

**Transfer to selected layouts is worse.** The frozen ensembles were applied to 33 layouts outside the candidate archive. For five shortlisted designs, direct and FE-assisted peak errors were 8.31% and 2.62% against the membrane model, and 13.08% and 7.56% against Abaqus. Both underestimated all five shell peaks. The shell results existed before fitting, so this is retrospective. For the 20 free-form winners, direct and assisted membrane errors were 10.87% and 3.18%. For eight rectangular references they were 8.23% and 3.92%. No experimental 1.77% claim is warranted.

Files — recovery/reproduced/candidates_v1.npz, mechanics/progressive_labels.csv, progressive_metrics.json, transformer_progressive.json, transformer_holdout.csv, transformer_search_N.csv and test_frozen_predictions.py. The [six nonlinear checkpoints](https://huggingface.co/datasets/Reza-Nadimi/polymorph/blob/e617328eb3f6e3b04f1e55c127605f6ba42dc279/checkpoints/progressive_transformer_v1.zip) have archive SHA-256 c668d506eacad5cda7b4fe7169e46e155aaf5e4cd1e41c1b63177ffa77136f59.

## 6. Optimization and generation

The pilot fixes a 10 mm circular radius, thin base, uniaxial loading and 15% added-mass ceiling. Seeds 731–735 were used for sampling. The separate inverse-screening pools in section 4 should not be mixed with these results.

1. Five NSGA-II runs evaluated 500 layouts each. Objectives were to maximize linear first-ply and fiber onset and minimize mass.
2. The 2,500 unique feasible layouts trained one conditional rectified flow transformer on first-ply rank. Sampling reused each seed's 64 noise fields at guidance scales 0, 1 and 2. All 960 post-projection evaluations met the screen mass cap. There were 959 unique generated maps and no exact training copies. Novelty by exact hash is a weak diversity test.
3. The best feasible screening onset per trial gave 20 winners. Refinement reused each selected design. Mean refined onsets were 17.06 kN for NSGA-II and 16.30, 17.06 and 17.40 kN for flow scales 0, 1 and 2. Scale two beat unguided sampling in all five seeds. The flow model used the evolutionary training solves and one fit across seeds. This comparison does not establish cost superiority.
4. We enumerated 885 centered rectangular layouts at eight nominal reinforcement areas. Rectangles used square clearance, one angle channel per layer and an optional inset layer. We chose the highest screening onset at each area. Matching counted second layers twice. Maximum refined mesh mass mismatch was 0.036 percentage points. Neither family was directly optimized for ultimate strength.
5. All 20 free-form and eight rectangular membrane histories reached the drop criterion. Free-form designs won 16/20 refined onset and 15/20 peak comparisons. Only flow_735_2 reversed sign. The separate 28 shell decks are prepared and checked, with no matched Abaqus results for this set yet.

| Method | Mean progressive peak kN | Mean added mass |
|---|---:|---:|
| NSGA-II | 41.13 | 13.77% |
| Flow 0 | 39.64 | 13.13% |
| Flow 1 | 41.40 | 13.21% |
| Flow 2 | 42.42 | 14.11% |

A higher average mass confounds the guided versus unguided peak comparison. At matched nominal area, six winners shared one rectangular reference. Treating all 20 differences as independent overstates the evidence.

| Blocks per quadrant | Wins / comparisons | Mean relative peak gain |
|---:|---:|---:|
| 36 | 3/3 | +6.69% |
| 37 | 0/1 | −2.59% |
| 38 | 0/2 | −5.47% |
| 39 | 3/3 | +0.87% |
| 40 | 6/6 | +6.83% |
| 41 | 2/2 | +10.27% |
| 42 | 0/1 | −1.80% |
| 43 | 1/2 | +0.58% |

Equal weighting of area means gives +1.92%. Resampling eight area means 100,000 times gave a 95% percentile interval of −1.53% to +5.48%. A two-sided sign-flip calculation over 256 assignments gave p = 0.359. These are exploratory diagnostics. Groups share a training population and opening, were induced by selected layouts, and may not be independent or symmetric under the null. Neither superiority nor equivalence has been demonstrated.

Evidence — mechanics/nsga_results/, flow_results/, rectangle_results/pairs.csv, search_results/comparison.csv, area_summary.json and area_inference.json under search_results. See also plot_paired_peaks.py and search_shell.py under mechanics. The [flow checkpoint](https://huggingface.co/datasets/Reza-Nadimi/polymorph/blob/8bfe650fa5b3d4199858315d429908204c38e0b6/checkpoints/flow_v1.pt) was uploaded and hash checked.

## 7. Original milestones and gaps

The following is an assessment of the original handoff plan. Thresholds are proposed project gates rather than external standards. Missing evidence is treated as open. Several useful pilots exist beyond the first unmet gate.

| Gate | Evidence now | What still needs to be done |
|---|---|---|
| G0 environment | Working Git/HF backups, Python and local Abaqus database tools. 18 Python unit tests passed in the latest run. | Re-establish SSH, verify solver licensing and compiler end to end, complete environment audit, dependency lock, clean-checkout test, Kaggle access and reproducible entry points. |
| G1 reference solver | Elastic checks, two Puck modes, 20 stepping comparisons. Peak test passed. Original onset test failed. | Agree prospectively on first-crossing measurement. Preserve failed criterion. Demonstrate 2× mesh changes below 2% peak and 3% onset on thin and thick reference coupons. Profile median and p95 runtime on 1,650 and 4,000 elements and address the 3 s target. Verify remaining constitutive assumptions. |
| G2 published experiments | Four reinforced numerical comparisons and diagnostics. | Reproduce six OHT and two thin/thick experimental strength cases. Freeze calibration using OHT1 only, check free length, require mean absolute error ≤6% and maximum ≤12%, two FPF errors within 15%, and thin damage landmarks within 10%. Rechecking published table arithmetic is insufficient. |
| G3 Abaqus verification | Five matched nonlinear cases plus separate benchmark runs. | Complete ≥200 linear comparisons including stress fields and ≥100 nonlinear cases for the UMAT path or justify the alternate ≥30 path. Target linear median ≤2%, 95% within 5%, stress L2 median ≤3%, nonlinear median ≤5% and p90 ≤10%. Explain systematic bias over 3%. Isolate geometric nonlinearity on ≥10 cases. |
| G4 faithful baseline | Projection, aligned meshes, restricted rectangle sweep and order of peaks. | Reproduce original masses, normalized gains, exact modified simulated annealing and rectangle NSGA-II. Match published weighted objectives within 3% in ≥3/5 seeds or improve them. Document bounds. Current free-form experiments cannot close this gate. |
| G5 data | 16,384 linear labels and 1,773 accepted experimental progressive peaks. | Target ≥300,000 low-fidelity and ≥30,000 valid high-fidelity cases after solver qualification. Verify deterministic regeneration, failure rate, high-performing coverage, split isolation, dataset card and authorized distribution. Current membrane labels are provisional. |
| G6 surrogates | Internal grouped pilot, five predictor variants and retrospective transfer checks. | Matched-budget architecture study, final locked ID/OOD tests, top-set recall, calibration, speed and hardware benchmark. Five predictor variants do not constitute five comparably tuned architectures. |
| G7 optimization | One condition, five seeds and exploratory area analysis. | Multiple fixed conditions, equal cost budgets of 500, 2,000 and 10,000 high-fidelity equivalents, strong reference at 20× budget, Pareto and hypervolume comparisons, independent trials and paired statistics. |
| G8 generation | Conditional flow and three guidance settings. | Pre-projection feasibility, diversity beyond duplicate counts, gradient guidance, three expert iterations, ID/OOD best-of-64 verified peak quality versus reference and time-to-design. |
| G9 RL | No completed campaign established. | SAC and PPO with at least three seeds and matched evaluation costs. Optional GRPO only with validity and reward-exploitation audits. |
| G10 robustness | Five shell checks, 28 comparison decks, three integration variants. | Run the decks, verify headline designs independently, test robustness of ranking, mesh and boundary assumptions, analyze load paths and damage maps for at least three designs. |
| G11 paper | Compiled 12-page preliminary PDF, figures, source and AI disclosure. | Complete result registry, citations and fresh novelty review, reproducible build, supplements and author claim review. Revise abstract and conclusions after validation. |
| G12 release | GitHub and public HF snapshots exist. | Final version tag, complete provenance, license and redistribution review, archival release and reproducibility check. |

## 8. Recommended execution order

1. **Resolve mechanics before scaling.** Keep the published restrained boundary as primary. Retrieve the failed mixed-law message logs. Compare grip discretization, reaction work, first damaged sites, solver increments, artificial energy and material response under controlled changes. Run the three prepared 731 variants. Distinguish onset sampling, equilibrium failure, degradation and localization.
2. **Close validation gaps.** Predefine the experimental comparisons, material parameter sources, stopping convention and convergence thresholds. Keep the 2,000-step miss in the record. Use a separate finer onset diagnostic or full refinement study with an explicit rationale. Do not choose the mesh that happens to match a peak.
3. **Rebuild the strongest rectangle comparison.** Reproduce the published optimizer and objective. Select both families using the same target and equivalent budgets. Reserve unseen conditions before optimization. Compare at the same continuous mass with the same layup and manufacturing constraints. Run and audit the 28 matched shells as an exploratory cross-check.
4. **Scale only after validation.** Preserve dataset versions and solver identities, rerun any invalidated labels, measure runtime and failure rates, then expand load and geometry coverage. Treat optimized designs as a separate distribution. Compare uncertainty and ranking under distribution shift.
5. **Choose the claims supported by evidence.** A negative or inconclusive superiority result is acceptable. A paper about verification, grip sensitivity and selected-design transfer may be stronger if gains disappear under better controls.

## 9. Recovery, execution and evidence map

A previous checkout was lost. The recovery record describes 1,076 recovered server files and 150 summaries, including partial and duplicate records. Seventeen reconstructed decks and two UMAT variants were checked against surviving materials. Earlier claims of missing files in recovery/README.md are chronological. Read the later recovery sections. The original complete local commit history, old AI checkpoints and original manuscript source were not established as recovered. New candidate data, checkpoints, scripts and the working draft were generated separately. No claim of byte-for-byte reconstruction of the entire lost project is made.

The pinned HF inventory contains 128 ODBs totaling 10,845,868,240 bytes. All 117 original entries matched the recorded server sizes and SHA-256 values against Hub metadata. Seven selected additional ODBs were downloaded, independently hash checked and extracted. The count of ODBs includes failures and does not equal the count of validated designs. See recovery/odb_snapshot.json, verify_snapshot.py and server_audit.json.

The last SSH check timed out on port 22. That does not establish server power state or job state. The local 20-case stepping job exited successfully. No new server computation is claimed. Use the project folder under the server Desktop for source and D drive project storage for heavy runs. Check existing exit files and active processes before restarting. Preserve credentials outside version control and shared review files. Code and compact outputs belong on GitHub, heavy public research artifacts on the approved HF dataset. Continue verified pushes after each change.

Useful checks from the repository root with the relevant Python dependencies installed follow. Local caches are required for some training and archival scripts. The original Abaqus releases and a compatible database reader are required for raw ODB re-extraction. These commands are a reviewer map, not proof of a clean-room rebuild.

~~~text
python -m unittest discover -s mechanics -p "test_*.py"
python mechanics/elastic_checks.py
python mechanics/step_reference.py
python mechanics/check_step_onset.py
python mechanics/refine_onset.py
python mechanics/check_puck.py
python mechanics/compare_inverse.py
python mechanics/shell_energy.py
python mechanics/check_search_progressive.py
python mechanics/area_summary.py
python mechanics/plot_paired_peaks.py
tectonic paper/draft.tex
~~~

For the frozen model check, place the six verified checkpoint files in the ignored local progressive_transformer cache under .venv and run mechanics/test_frozen_predictions.py. The data and training scripts also use the archived linear shards under .venv/linear_v1. Exact environment locking and automated cache bootstrap remain open.

## 10. Requested independent feedback

Please prioritize findings by severity and distinguish errors in the current analysis from useful future experiments. For each major objection, identify the smallest decisive experiment, required inputs, expected evidence and an acceptance rule. The most useful questions are below.

1. Which mechanisms best explain the thick and overlap deficit? How would you distinguish a grip singularity from physical grip failure, mesh bias, ply order, damage update and membrane kinematics without tuning to the answer?
2. Is the mixed-law energy interaction defensible for these material properties? How should characteristic length, compression and shear dissipation be treated? What evidence would justify trusting the post-peak response?
3. Is the proposed onset-only refinement sufficient for the specific stepping discrepancy? What stronger test would avoid circular verification when the two solvers share failure functions?
4. Is the rectangle family competitive? How should mass matching, search cost, objective choice, manufacturability and separate training costs be enforced?
5. What is the appropriate experimental unit for inference with shared references, shared training and only one condition? Suggest a prospective design and power calculation that avoids pseudoreplication.
6. Can the surrogate support reliable shortlisting given the difference between internal validation and selected-design error? Which independent splits, calibration checks and solver-transfer tests should come first?
7. Which claims could survive peer review now, which must be removed, and what would be a credible minimum publishable study if the free-form advantage remains inconclusive?

Please end with a ranked list of the next five actions and a recommendation on whether to prioritize a mechanics paper, an optimization paper or a staged two-paper program.
