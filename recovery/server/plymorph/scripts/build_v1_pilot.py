"""Build a matched S4R pilot and request stresses at each ply midpoint."""
from pathlib import Path
import argparse
from open_hole_elastic import write_deck


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    write_deck(args.output, rings=15, stations=110)
    deck = args.output.read_text(encoding="ascii")
    marker = "*Element Output, directions=YES\n"
    assert deck.count(marker) == 1
    sections = ", ".join(map(str, range(2, 36, 3)))
    args.output.write_text(deck.replace(marker, marker + sections + "\n"), encoding="ascii")


if __name__ == "__main__":
    main()
