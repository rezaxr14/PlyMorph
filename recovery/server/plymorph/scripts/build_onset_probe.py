"""Resolve matrix initiation over 0.5305 to 0.55 mm at 0.0005 mm intervals."""
from pathlib import Path

root = Path(__file__).resolve().parents[1] / "abaqus"
source = (root / "open_hole_pda.inp").read_text(encoding="ascii")
head, step = source.split("*Step, name=PROGRESSIVE")
step = step.replace("*Static\n0.00001, 1., 1.e-9, 0.0025",
                    "*Static, direct\n0.025, 1.")
step = step.replace("*Boundary\nGRIP_RIGHT, 1, 1, 3.",
                    "*Boundary, amplitude=ONSET\nGRIP_RIGHT, 1, 1, 1.")
step = step.replace("field, frequency=25", "field, frequency=1")
step = step.replace("S, SDV", "SDV3")
assert "amplitude=ONSET" in step and "direct" in step
(root / "onset.inp").write_text(head + "*Amplitude, name=ONSET\n0., 0., 0.025, 0.5305, 1., 0.55\n"
                               + "*Step, name=PROGRESSIVE" + step, encoding="ascii")
