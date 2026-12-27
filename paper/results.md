# Grip sensitivity in reinforced open-hole laminates

Working results section for PlyMorph

## Comparison with the reinforced plate benchmarks

We evaluated four reinforcement layouts with prescribed axial displacement
and restrained transverse motion at both ends. The reference values are
the numerical predictions in Table 5 of the base paper. We compared
these predictions with two independent calculations on aligned meshes.
The first uses archived Abaqus S4R shell analyses with a relaxed damage
update. The second uses a bilinear membrane formulation with four-point
quadrature and instantaneous changes in stiffness. We recorded the
maximum reaction preceding the first 10% drop from the running maximum.

![Aligned reaction histories](figures/aligned.png)

**Figure 1.** Reactions under prescribed displacement. Dashed lines mark
the published peaks. The membrane histories end on detecting a 10% load
drop. The vertical segments represent damage redistribution at fixed
displacement. The archived shell histories continue to 3 mm.

| Layout | Published peak (kN) | Shell (kN) | Membrane (kN) | Membrane error |
|---|---:|---:|---:|---:|
| Single thin | 34.50 | 35.15 | 35.30 | +2.31% |
| Single thick | 49.19 | 44.73 | 41.79 | −15.05% |
| Double strips | 54.45 | 51.85 | 53.61 | −1.55% |
| Overlap | 49.16 | 44.30 | 41.75 | −15.07% |

The double-strip calculation initially failed to settle on a consistent
tension or compression branch when the centroid sign was imposed across
the entire element. Resolving the active branch separately at each
quadrature point restored equilibrium within four iterations. This
change shifted the other three peak loads by less than 2 N each.

## Influence of grip discretization

The earliest recorded fiber damage in the thick and overlapping shell
models affected four elements at the grip corners. We therefore varied
the terminal element widths and heights independently, retaining all
4,032 elements, the reinforcement boundaries and the central 150 mm
of the mesh. We solved eight additional membrane models under the
original clamped conditions.

![Grip sensitivity](figures/grips.png)

**Figure 2.** Axial and transverse spacing factors multiply the original
end-column width and corner element height. The unmodified mesh is
shown in the first row. The two panels have different horizontal scales.

Halving the axial spacing alone reduced the single thick peak from
41.79 to 38.70 kN. Halving the transverse spacing alone increased it to
43.45 kN. The overlapping layout followed the same pattern. Across all
five meshes per layout the central linear onset changed by less than
0.3 N. This contrast places the sensitivity near the loaded boundaries
and shows why a fixed element count cannot establish mesh independence.

Allowing contraction at both ends while suppressing rigid translation
raised the membrane peaks to 50.49 and 50.31 kN. The corresponding
shell peaks were 50.19 and 50.04 kN. The second shell calculation
terminated at 2.865 mm after a major drop. This diagnostic changes
the prescribed end conditions and is excluded from the main comparison.
The clamped discrepancy remains unresolved.

## Reproduction

Run mechanics/plot_results.py from the project root. The plotted
histories and numerical checks are described in the
[mechanics notes](../mechanics/README.md).

## Linear surrogate development

We trained five conditioned spatial transformers on 5,266 feasible
training rows and selected one checkpoint per seed using 623 validation
rows. The quadratic ridge comparator used the same conditions and
channel averages. The transformer additionally used spatial layout.
Consequently this comparison measures both representation and model
differences. Errors refer to the linear solver on the screening mesh.

| Target | Ridge MAPE | Ensemble MAPE | Ensemble Spearman | Top 30 recovered |
|---|---:|---:|---:|---:|
| Axial stiffness | 1.30% | 0.37% | 0.9997 | 29 |
| First-ply onset | 9.61% | 2.98% | 0.9896 | 27 |
| Linear fiber onset | 10.26% | 2.66% | 0.9917 | 28 |

Validation data informed checkpoint selection. These figures do not
measure final test performance. In a separate 1,024-design mesh study,
the median absolute first-ply change on refinement was 7.49%. Agreement
with the screening mesh alone therefore cannot establish physical
accuracy or transfer to progressive failure.

## Fixed-condition inverse screening

To separate design ranking from the effects of hole shape and loading,
we held the circular opening radius at 10 mm, selected the thin 12-ply
base and imposed uniaxial displacement with a 15% mass-increase cap.
For each of five seeds we projected 128 smooth random fields onto
symmetric 5 mm reinforcement blocks. We ranked the resulting layouts
by predicted first-ply load and evaluated the top eight directly.
We then evaluated the remainder for a retrospective ranking check.
The shortlist contained the best linear onset in every pool. It recovered
five or six of each pool's eight highest-ranked designs.

![Reinforcement maps and progressive predictions](figures/inverse.png)

**Figure 3.** Each panel displays the 90 by 50 mm design region in
millimetres relative to the hole centre. Colours represent balanced
ply pairs per face. Split cells contain two pairs. The curves show
membrane predictions for each selected layout up to the first 10%
drop. Panel labels identify the seed and simulated peak.

| Seed | Added mass (%) | Onset (kN) | Refined onset (kN) | Progressive peak (kN) |
|---|---:|---:|---:|---:|
| 731 | 14.80 | 18.05 | 17.42 | 42.81 |
| 732 | 14.80 | 16.56 | 16.27 | 40.12 |
| 733 | 14.81 | 17.11 | 16.51 | 39.05 |
| 734 | 14.80 | 17.29 | 16.77 | 40.61 |
| 735 | 14.80 | 16.59 | 16.07 | 38.91 |

The five first-event loads agreed with the independent linear analyses.
Refinement reduced every selected onset. The highest progressive peak
was 42.81 kN for seed 731. Progressive analyses were restricted to the
selected designs, so the best ultimate load in each pool is unknown.
These calculations use the instantaneous degradation model and have
not been verified against new shell runs or physical experiments.

## Energy-law diagnostics on the unreinforced thin plate

All five archived energy runs crossed the admissibility limit for
matrix tension. The original interaction assigned the opening energy
to the entire matrix driving term, including shear. The revised model
weights the normal and shear energy densities separately using 0.277
and 0.788 N/mm. These are [IM7/8552 proxy data, slide 10](https://ntrs.nasa.gov/api/citations/20200003456/downloads/20200003456.pdf#page=10).
The material in the benchmark is different. For this sensitivity study
we retained the original strengths, elastic constants and clamped ends.

| Elements | Last displacement (mm) | Guard element centroid (mm) | Characteristic length (mm) |
|---|---:|---:|---:|
| 1,650 | 1.224 | (8.19, 15.35) | 1.17 |
| 3,300 | 1.270 | (−97.62, 21.62) | 5.19 |
| 4,000 | 1.247 | (−98.21, 21.40) | 4.78 |

None of these three analyses reached a 10% reaction drop. The last
recorded force therefore does not establish ultimate load. The revised
3,300- and 4,000-element runs failed close to a grip. The 1,650-element
run stopped in the interior, indicating that a change restricted to
the grip alone would leave other potential problem regions.
