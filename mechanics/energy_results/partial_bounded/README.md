# Bounded mesh diagnostic

The archived 12,700-element mixed-law S4 run exited with an error at
1.59249 mm. The 28.609 kN reaction at that point is a partial observation.
The ODB reports no analysis error text. The server message log is required
to identify the termination mechanism.

Run last_modes.py with Abaqus Python in a directory containing the upgraded
model.odb. It extracts the terminal accepted state from the four pairs of
history and length ratio fields. Run check_bounded.py with NumPy and SciPy
to verify the curve, locate extreme elements and regenerate audit.json.

The smallest stored matrix ratios were 1.123 in tension and 1.046 in
compression. Both occurred near the restrained grip. These are accepted
initiation states and do not reveal the rejected trial state.

The mixed law requires characteristic length strictly below Gc FI² / W
on the stress ray at onset. Here W includes the shear weighting from
mixed.for. A scan of 100,001 directions per sign gives minima of 1.073 mm
for opening with shear and 0.164 mm for compression with shear. The latter
depends on the assumed compression toughness of 0.5 N/mm. Neither a bound
on element area nor a successful pure shear check certifies all directions.
