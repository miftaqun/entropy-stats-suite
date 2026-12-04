#!/usr/bin/env python3
"""Demo: draw 4,096 bytes from the OS CSPRNG and print the full stats summary.

Run it with:  python3 demo.py
"""
import secrets

from entropy_stats import summarize


def main() -> None:
    sample = secrets.token_bytes(4096)
    s = summarize(sample)
    r = s["runs"]
    print(f"Sample size              : {s['n']} bytes (secrets.token_bytes, OS CSPRNG)")
    print(f"Shannon entropy per byte : {s['entropy_bits_per_byte']:.4f} bit  (theoretical max 8.0000)")
    print(f"Chi-square (df=255)      : {s['chi_square']:.1f}  (healthy ~200-310, mean 255)")
    print(f"Mean byte value          : {s['mean_byte']:.2f}  (ideal 127.50)")
    print(f"Runs test (high bit)     : {r['runs']} runs, expected ~{r['expected_runs']:.0f}, "
          f"z = {r['z_score']:+.2f}, transitions {r['transition_ratio'] * 100:.1f}% (ideal ~50%)")
    print(f"Histogram (16 bins)      : {s['histogram16']}")
    print(f"First 16 bytes (hex)     : {sample[:16].hex()}")
    print(f"Verdict                  : {s['verdict']}")


if __name__ == "__main__":
    main()
