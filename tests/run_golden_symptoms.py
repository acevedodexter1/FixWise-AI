"""Run local keyword fallback goldens; this never initializes the app or calls an AI API."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from services.symptom_service import detect_category


DATA = Path(__file__).with_name("golden_symptoms.json")


def main():
    cases = json.loads(DATA.read_text(encoding="utf-8"))
    totals = {}
    mismatches = []
    for group in ("categories", "edge_cases"):
        for label, samples in cases[group].items():
            good = 0
            for sample in samples:
                actual = detect_category(sample["input"])
                expected = sample["expected"]
                good += actual == expected
                if actual != expected:
                    mismatches.append((label, sample["input"], expected, actual))
            totals[label] = (good, len(samples))

    for label, (good, total) in totals.items():
        print(f"{label}: {good}/{total} ({good / total:.0%})")
    print(f"Frozen fallback golden set accuracy: {sum(x for x, _ in totals.values())}/{sum(n for _, n in totals.values())} "
          f"({sum(x for x, _ in totals.values()) / sum(n for _, n in totals.values()):.1%})")
    print(f"Mismatches: {len(mismatches)}")
    for label, text, expected, actual in mismatches:
        print(f"  [{label}] {text!r} expected={expected}, actual={actual}")
    return 1 if mismatches else 0


if __name__ == "__main__":
    raise SystemExit(main())
