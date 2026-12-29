# PlyMorph

PlyMorph studies how local composite reinforcement changes damage onset
and strength around a hole. This checkout combines recovered Abaqus
artifacts with newly implemented solvers and screening models.

- [Independent review brief](docs/INDEPENDENT_REVIEW.md) summarizes results, gaps and review questions.
- [Working paper PDF](paper/draft.pdf) and [LaTeX source](paper/draft.tex)
  present the current evidence. Compile with `tectonic paper/draft.tex`.
- [Benchmark results and figures](paper/results.md) compare the four
  reinforced layouts and show sensitivity to the grip mesh.
- [Mechanics and reproduction commands](mechanics/README.md) cover the
  linear solver, progressive damage and transformer screening ensemble.
- [Recovery record](recovery/README.md) distinguishes recovered data from
  regenerated inputs and records gaps in the original checkout.
- [Public data archive](https://huggingface.co/datasets/Reza-Nadimi/polymorph)
  holds input maps, linear screening labels and solver databases.
  Check the dataset card before using diagnostic runs.

## Verification

With Python, NumPy and SciPy installed, run from the repository root

    python -m unittest discover -s mechanics
    python mechanics/check_integrated.py
    python mechanics/check_grip.py
    python mechanics/check_sliding.py
    python mechanics/check_pilot.py

Run python mechanics/plot_results.py with Matplotlib to regenerate
the two figures. The archived decks use N, mm and MPa.

## Interpretation

All four aligned membrane cases reached the first major load drop.
Thick and overlapping peaks remain about 15% below published numerical
values. Predictions depend on grip discretization. The transformer
ensemble estimates linear screening quantities only. Experimental
progressive results require separate validation before design use.

The original Git history remains unavailable. The publication, private
handoff, credentials, server path index and heavy Abaqus databases
are excluded from this checkout.
