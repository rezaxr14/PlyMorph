"""Generate an independent Abaqus Standard progressive-damage pilot."""
import argparse
from pathlib import Path
import tempfile
from open_hole_elastic import write_deck


def generate(path: Path, rings: int, stations: int, case: str) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / "base.inp"
        write_deck(base, rings, stations)
        mesh = base.read_text(encoding="ascii").split("*Material, name=CFRP")[0]
    mesh = mesh.replace("type=S4R", "type=S4")
    lines = [mesh.rstrip(),
             "*Material, name=PUCK",
             "*Depvar", "7",
             "*User Material, constants=9",
             "130000., 9000., 0.34, 4250., 2330., -1500., 47., -235.",
             "79.",
             "*Orientation, name=GLOBAL_PLY_AXES",
             "1., 0., 0., 0., 1., 0.", "3, 0.",
             "*Shell Section, elset=PLATE, composite, orientation=GLOBAL_PLY_AXES"]
    stack = (0, 0, 45, 45, -45, -45)
    lines.extend(f"0.125, 3, PUCK, {a}" for a in (*stack, *reversed(stack)))
    lines.extend(["*Transverse Shear Stiffness", "5312.5, 5312.5, 0.",
                  "*Boundary", "ALL_NODES, 3, 5, 0.",
                  "GRIP_LEFT, 1, 2, 0.", "GRIP_RIGHT, 2, 2, 0.",
                  "*Step, name=PROGRESSIVE, nlgeom=NO, inc=10000",
                  "*Static", "1., 1." if case == "elastic" else "0.00001, 1., 1.e-9, 0.0025",
                  "*Boundary", "GRIP_RIGHT, 1, 1, " + ("0.1" if case == "elastic" else "3."),
                  "*Output, history, frequency=1",
                  "*Node Output, nset=GRIP_RIGHT", "RF1, U1",
                  "*Output, field, frequency=1" if case == "elastic" else "*Output, field, frequency=25",
                  "*Node Output", "U",
                  "*Element Output, directions=YES",
                  ", ".join(str(n) for n in range(2, 36, 3)), "S, SDV",
                  "*End Step"])
    path.write_text("\n".join(lines) + "\n", encoding="ascii")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--rings", type=int, default=15)
    parser.add_argument("--stations", type=int, default=110)
    parser.add_argument("--case", choices=("elastic", "progressive"), default="progressive")
    args = parser.parse_args()
    generate(args.output, args.rings, args.stations, args.case)

