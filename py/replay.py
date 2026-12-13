"""Replays a Datum Plot study from a command line (0.5.2, G10): python replay.py study.zip [report.txt]
Runs every analysis again on the study's own data and compares each value with the one saved. Prints the check list
(and writes it to report.txt when given); exits 0 when everything agrees, 1 when something differs, 2 when the
study cannot be read."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main(argv):
    try:  # a Windows console's own encoding cannot show ✓ and ✗
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    from datum import study
    try:
        r = study.replay(argv[0])
    except Exception as e:  # noqa: BLE001
        print(f"Datum Plot could not replay {argv[0]}: {e}")
        return 2
    text = study.report_text(r, argv[0])
    if len(argv) > 1:
        with open(argv[1], "w", encoding="utf-8") as f:
            f.write(text)
    sys.stdout.write(text)
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
