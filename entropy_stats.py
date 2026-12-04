"""entropy_stats — small, dependency-free randomness statistics for byte samples.

Born from the "Lampu Lava Digital" (Digital Lava Lamp) project, a playful
homage to Cloudflare's Lavarand: a wall of lava lamps whose chaotic motion
feeds a real entropy pool. This module implements the same basic statistical
checks the project shows on its dashboard — Shannon entropy, a chi-square
uniformity test, a runs test, the byte mean, and a 16-bin histogram — so you
can sanity-check a sample of random bytes from any source.

Honest scope: these statistics *describe a sample*. A good score means "no
obvious pattern was detected in this sample", not "this source is certified
truly random". Never use a homemade RNG for seed phrases, private keys, or
anything security-critical — use your operating system's CSPRNG instead.

Standard library only. Python 3.8+.
"""

from __future__ import annotations

import math
from collections import Counter

__all__ = [
    "shannon_entropy",
    "chi_square_uniform",
    "runs_test",
    "mean_byte",
    "histogram",
    "summarize",
]

BYTE_VALUES = 256
IDEAL_MEAN = 127.5  # mean of a uniform distribution over byte values 0..255


def _as_bytes(data) -> bytes:
    """Accept bytes/bytearray or any iterable of ints 0..255 and return bytes."""
    if isinstance(data, (bytes, bytearray)):
        return bytes(data)
    return bytes(data)


def shannon_entropy(data) -> float:
    """Shannon entropy of the byte-value distribution, in bits per byte.

    Returns a float in [0.0, 8.0]. 8.0 means every byte value is equally
    likely (maximum unpredictability per byte); 0.0 means the sample is a
    single repeated byte value. Empty input returns 0.0.
    """
    data = _as_bytes(data)
    n = len(data)
    if n == 0:
        return 0.0
    counts = Counter(data)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


def chi_square_uniform(data) -> float:
    """Chi-square statistic of the byte counts against a uniform expectation.

    Compares how often each of the 256 byte values appears with the count
    expected if the distribution were perfectly uniform (n / 256 each).
    Degrees of freedom = 255, so a healthy random sample typically lands
    near 255 (roughly 200-310). 0.0 means a perfectly even spread; very
    large values mean a skewed distribution. Empty input returns 0.0.
    """
    data = _as_bytes(data)
    n = len(data)
    if n == 0:
        return 0.0
    counts = Counter(data)
    expected = n / BYTE_VALUES
    # Counter only holds observed values; unobserved values contribute
    # (0 - expected)^2 / expected each, which is just `expected` per value.
    observed_part = sum((c - expected) ** 2 / expected for c in counts.values())
    missing_part = (BYTE_VALUES - len(counts)) * expected
    return observed_part + missing_part


def runs_test(data) -> dict:
    """Wald-Wolfowitz runs test on the high-bit sequence of the bytes.

    Each byte is classified as "above" (>= 128) or "below" (< 128). A *run*
    is a maximal streak of the same class. Too few or too many runs compared
    with the expectation suggests pattern (e.g. slow drift or rapid
    alternation). Accepts bytes, or an iterable of bits/bools/0-1 ints
    (pass ``bits=True`` semantics by giving values 0/1 — they are treated as
    below/above directly).

    Returns a dict with:
      - ``runs``: number of runs observed
      - ``n``: number of classified symbols
      - ``n_above`` / ``n_below``: class counts
      - ``expected_runs``: expected runs under randomness
      - ``z_score``: standardised deviation (roughly |z| < 2 is unremarkable)
      - ``transition_ratio``: fraction of adjacent pairs that change class
        (ideal ≈ 0.5)
    """
    if isinstance(data, (bytes, bytearray)):
        symbols = [1 if b >= 128 else 0 for b in data]
    else:
        symbols = [1 if v else 0 for v in data]
    n = len(symbols)
    if n == 0:
        return {
            "runs": 0,
            "n": 0,
            "n_above": 0,
            "n_below": 0,
            "expected_runs": 0.0,
            "z_score": 0.0,
            "transition_ratio": 0.0,
        }
    n_above = sum(symbols)
    n_below = n - n_above
    transitions = sum(1 for a, b in zip(symbols, symbols[1:]) if a != b)
    runs = transitions + 1
    if n_above == 0 or n_below == 0:
        expected = 1.0
        z = 0.0
    else:
        expected = (2 * n_above * n_below) / n + 1
        variance = (
            (2 * n_above * n_below * (2 * n_above * n_below - n))
            / (n * n * (n - 1))
        ) if n > 1 else 0.0
        z = (runs - expected) / math.sqrt(variance) if variance > 0 else 0.0
    return {
        "runs": runs,
        "n": n,
        "n_above": n_above,
        "n_below": n_below,
        "expected_runs": expected,
        "z_score": z,
        "transition_ratio": transitions / (n - 1) if n > 1 else 0.0,
    }


def mean_byte(data) -> float:
    """Arithmetic mean of the byte values. Ideal for uniform data: 127.5.

    Empty input returns 0.0.
    """
    data = _as_bytes(data)
    if not data:
        return 0.0
    return sum(data) / len(data)


def histogram(data, bins: int = 16) -> list:
    """Histogram of byte values grouped into ``bins`` equal ranges.

    With the default 16 bins, bin *i* counts bytes in [16*i, 16*i + 15],
    matching the dashboard chart of the Lampu Lava Digital app.
    """
    data = _as_bytes(data)
    width = BYTE_VALUES // bins
    out = [0] * bins
    for b in data:
        out[min(b // width, bins - 1)] += 1
    return out


def _verdict(n: int, entropy: float, chi2: float) -> str:
    """Plain-language verdict, using the same thresholds as the app."""
    if n < 256:
        return (
            "Insufficient sample: collect at least 256 bytes before judging "
            "the quality of a source."
        )
    if entropy > 7.9 and 180 < chi2 < 330:
        return (
            "Excellent: entropy is close to the 8-bit maximum and the "
            "distribution is even — no obvious pattern detected in this sample."
        )
    if entropy > 7.5:
        return (
            "Fair: entropy is decent, but the distribution is not ideal yet — "
            "test a larger sample for a more reliable picture."
        )
    return (
        "Poor / skewed: the sample is small or visibly patterned — "
        "do not trust this source without further investigation."
    )


def summarize(data) -> dict:
    """Run all checks over ``data`` and return them in one dict.

    Keys: ``n``, ``entropy_bits_per_byte``, ``chi_square`` (df=255),
    ``mean_byte``, ``runs`` (the full runs_test dict), ``histogram16``,
    and ``verdict`` (a plain-language string).
    """
    data = _as_bytes(data)
    entropy = shannon_entropy(data)
    chi2 = chi_square_uniform(data)
    return {
        "n": len(data),
        "entropy_bits_per_byte": entropy,
        "chi_square": chi2,
        "mean_byte": mean_byte(data),
        "runs": runs_test(data),
        "histogram16": histogram(data, 16),
        "verdict": _verdict(len(data), entropy, chi2),
    }
