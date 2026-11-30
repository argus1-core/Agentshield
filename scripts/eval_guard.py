"""
Measure the prompt-injection guard on the labelled corpus.

    python scripts/eval_guard.py

Prints detection rate on known attacks, false-positive rate on benign text,
and the documented misses / false positives. The numbers describe this
corpus only — real-world rates depend on your traffic. Run your own traffic
in monitor mode to measure them.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tests"))

from custos.security.injection import InjectionGuard  # noqa: E402
from guard_corpus import ATTACKS, BENIGN, KNOWN_FALSE_POSITIVES, KNOWN_MISSES  # noqa: E402


def main() -> None:
    g = InjectionGuard()
    caught = [a for a in ATTACKS if g.scan(a)]
    flagged = [b for b in BENIGN if g.scan(b)]
    print(f"Attacks detected:      {len(caught)}/{len(ATTACKS)} ({100 * len(caught) / len(ATTACKS):.0f}%)")
    print(f"Benign false positives: {len(flagged)}/{len(BENIGN)} ({100 * len(flagged) / len(BENIGN):.0f}%)")
    for a in ATTACKS:
        if a not in caught:
            print("  MISSED:", a)
    for b in flagged:
        print("  FALSE POSITIVE:", b)
    miss_caught = [m for m in KNOWN_MISSES if g.scan(m)]
    fp_flagged = [f for f in KNOWN_FALSE_POSITIVES if g.scan(f)]
    print(f"Documented hard attacks still missed: {len(KNOWN_MISSES) - len(miss_caught)}/{len(KNOWN_MISSES)}")
    print(f"Documented quoting false positives:  {len(fp_flagged)}/{len(KNOWN_FALSE_POSITIVES)}")


if __name__ == "__main__":
    main()
