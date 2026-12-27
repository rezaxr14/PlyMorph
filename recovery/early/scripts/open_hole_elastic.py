"""Write the PlyMorph thin, unreinforced open-hole elastic Abaqus pilot."""

import argparse
import math
from pathlib import Path


def write_deck(path: Path, rings: int) -> None:
    # Coordinates are centred on the hole. Units are N, mm and MPa.
    half_length, half_width, radius = 100.0, 25.0, 10.0
    corner = math.atan2(half_width, half_length)
    cuts = (corner, math.pi - corner, math.pi + corner,
            2 * math.pi - corner, 2 * math.pi + corner)
    angles = []
    for low, high in zip(cuts, cuts[1:]):
        intervals = round(128 * (high - low) / (2 * math.pi))
        angles.extend(low + (high - low) * i / intervals for i in range(intervals))

    per_ring = len(angles)
    left, right = [], []
    lines = [
        "*Heading",
        "PlyMorph unreinforced circular-hole elastic pilot, thin laminate",
        "** G13 and G23 assumed equal to G12 for this bending-constrained pilot.",
        "*Node, nset=ALL_NODES",
    ]
    for ring in range(rings + 1):
        fraction = (ring / rings) ** 1.6
        for i, angle in enumerate(angles, start=1):
            dx, dy = math.cos(angle), math.sin(angle)
            outer_radius = 1 / max(abs(dx) / half_length, abs(dy) / half_width)
            radial = radius + fraction * (outer_radius - radius)
            x, y = radial * dx, radial * dy
            node = ring * per_ring + i
            lines.append(f"{node}, {x:.9f}, {y:.9f}, 0.")
            if ring == rings and math.isclose(abs(x), half_length):
                (left if x < 0 else right).append(node)

    lines.append("*Element, type=S4R, elset=PLATE")
    for ring in range(rings):
        for i in range(per_ring):
            inner = ring * per_ring + i + 1
            inner_next = ring * per_ring + (i + 1) % per_ring + 1
            lines.append(f"{inner}, {inner}, {inner + per_ring}, "
                         f"{inner_next + per_ring}, {inner_next}")

    for name, nodes in (("GRIP_LEFT", left), ("GRIP_RIGHT", right)):
        lines.append(f"*Nset, nset={name}")
        for start in range(0, len(nodes), 12):
            lines.append(", ".join(map(str, nodes[start:start + 12])))

    lines.extend([
        "*Material, name=CFRP",
        "*Elastic, type=LAMINA",
        "130000., 9000., 0.34, 4250., 4250., 4250.",
        "*Orientation, name=GLOBAL_PLY_AXES",
        "1., 0., 0., 0., 1., 0.",
        "3, 0.",
        "*Shell Section, elset=PLATE, composite, orientation=GLOBAL_PLY_AXES",
    ])
    half_stack = (0, 0, 45, 45, -45, -45)
    lines.extend(f"0.125, 3, CFRP, {angle}" for angle in (*half_stack, *reversed(half_stack)))
    lines.extend([
        "*Boundary",
        "ALL_NODES, 3, 5, 0.",
        "GRIP_LEFT, 1, 2, 0.",
        "GRIP_RIGHT, 2, 2, 0.",
        "*Step, name=ELASTIC_TENSION, nlgeom=NO",
        "*Static",
        "1., 1.",
        "*Boundary",
        "GRIP_RIGHT, 1, 1, 0.1",
        "*Output, field",
        "*Node Output",
        "U, RF",
        "*Element Output, directions=YES",
        "S, E",
        "*Node Print, nset=GRIP_RIGHT, totals=YES, summary=NO",
        "RF1",
        "*End Step",
    ])
    path.write_text("\n".join(lines) + "\n", encoding="ascii")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rings", type=int, default=24)
    args = parser.parse_args()
    if args.rings < 4:
        parser.error("--rings must be at least 4")
    write_deck(args.output, args.rings)
