"""Generate homogeneous plane-stress UMAT regression decks."""
from pathlib import Path

CASES = {
    "fiber_tension": (2800., 0., 0.),
    "fiber_compression": (-1800., 0., 0.),
    "matrix_tension": (0., 60., 0.),
    "matrix_b": (0., -20., 110.),
    "matrix_c": (0., -300., 0.),
    "shear": (0., 1., 110.),
}


def write_cases(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    e1, e2, nu, g = 130000., 9000., 0.34, 4250.
    for name, (s1, s2, tau) in CASES.items():
        # Plane-stress compliance, engineering shear strain.
        ex = s1 / e1 - nu * s2 / e1
        ey = s2 / e2 - nu * s1 / e1
        gamma = tau / g
        lines = [
            "*Heading", "Single element " + name,
            "*Node", "1, 0., 0.", "2, 1., 0.", "3, 1., 1.", "4, 0., 1.",
            "*Element, type=CPS4, elset=E", "1, 1, 2, 3, 4",
            "*Material, name=PUCK", "*Depvar", "7",
            "*User Material, constants=9",
            "130000., 9000., 0.34, 4250., 2330., -1500., 47., -235.", "79.",
            "*Solid Section, elset=E, material=PUCK", "1.",
            "*Step, name=LOAD, inc=1000", "*Static", "0.005, 1., 1.e-9, 0.01",
            "*Boundary",
        ]
        for node, (x, y) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)), 1):
            lines += [f"{node}, 1, 1, {ex*x + gamma*y/2:.12g}",
                      f"{node}, 2, 2, {ey*y + gamma*x/2:.12g}"]
        lines += ["*Output, field, frequency=1", "*Element Output", "S, SDV",
                  "*Node Output", "U, RF", "*End Step"]
        (directory / (name + ".inp")).write_text("\n".join(lines) + "\n", encoding="ascii")


if __name__ == "__main__":
    write_cases(Path(__file__).resolve().parents[1] / "abaqus" / "regression")
