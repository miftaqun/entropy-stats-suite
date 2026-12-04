/**
 * entropy_stats.js — small, dependency-free randomness statistics for byte
 * samples. JavaScript mirror of entropy_stats.py (same functions, same
 * thresholds, same verdicts).
 *
 * Born from the "Lampu Lava Digital" (Digital Lava Lamp) project, a playful
 * homage to Cloudflare's Lavarand. These statistics *describe a sample* —
 * a good score means "no obvious pattern detected", not "certified truly
 * random". Never use a homemade RNG for seed phrases or private keys.
 *
 * Works in Node.js (module.exports) and in the browser (window.EntropyStats).
 */
(function (global) {
  'use strict';

  var BYTE_VALUES = 256;
  var IDEAL_MEAN = 127.5; // mean of a uniform distribution over 0..255

  function toArray(data) {
    if (data == null) return [];
    if (Array.isArray(data)) return data.slice();
    return Array.prototype.slice.call(data); // Uint8Array and friends
  }

  function counts256(arr) {
    var counts = new Array(BYTE_VALUES).fill(0);
    for (var i = 0; i < arr.length; i++) counts[arr[i] & 255]++;
    return counts;
  }

  /** Shannon entropy of the byte-value distribution, in bits per byte [0..8]. */
  function shannonEntropy(data) {
    var arr = toArray(data);
    var n = arr.length;
    if (n === 0) return 0;
    var counts = counts256(arr);
    var entropy = 0;
    for (var v = 0; v < BYTE_VALUES; v++) {
      if (counts[v] > 0) {
        var p = counts[v] / n;
        entropy -= p * Math.log2(p);
      }
    }
    return entropy;
  }

  /**
   * Chi-square statistic of the byte counts against a uniform expectation.
   * Degrees of freedom = 255; a healthy random sample lands roughly in
   * 200-310. 0 means a perfectly even spread.
   */
  function chiSquareUniform(data) {
    var arr = toArray(data);
    var n = arr.length;
    if (n === 0) return 0;
    var counts = counts256(arr);
    var expected = n / BYTE_VALUES;
    var chi = 0;
    for (var v = 0; v < BYTE_VALUES; v++) {
      var d = counts[v] - expected;
      chi += (d * d) / expected;
    }
    return chi;
  }

  /**
   * Wald-Wolfowitz runs test on the high-bit sequence (byte >= 128 = above).
   * Accepts bytes or an array of bits/bools. Returns an object with runs, n,
   * nAbove, nBelow, expectedRuns, zScore and transitionRatio (ideal ~0.5).
   */
  function runsTest(data) {
    var symbols;
    if (data instanceof Uint8Array) {
      // Byte input: classify by the high bit, exactly like the Python version.
      symbols = toArray(data).map(function (b) { return b >= 128 ? 1 : 0; });
    } else if (Array.isArray(data)) {
      // Array input: if it holds byte values (> 1 anywhere) classify by the
      // high bit; a pure 0/1 (or boolean) array is taken as bits directly.
      var looksLikeBytes = data.some(function (v) { return typeof v === 'number' && v > 1; });
      symbols = data.map(function (v) { return looksLikeBytes ? (v >= 128 ? 1 : 0) : (v ? 1 : 0); });
    } else {
      symbols = [];
    }
    var n = symbols.length;
    if (n === 0) {
      return { runs: 0, n: 0, nAbove: 0, nBelow: 0, expectedRuns: 0, zScore: 0, transitionRatio: 0 };
    }
    var nAbove = symbols.reduce(function (a, b) { return a + b; }, 0);
    var nBelow = n - nAbove;
    var transitions = 0;
    for (var i = 1; i < n; i++) if (symbols[i] !== symbols[i - 1]) transitions++;
    var runs = transitions + 1;
    var expected = 1;
    var z = 0;
    if (nAbove > 0 && nBelow > 0) {
      expected = (2 * nAbove * nBelow) / n + 1;
      var variance = n > 1
        ? (2 * nAbove * nBelow * (2 * nAbove * nBelow - n)) / (n * n * (n - 1))
        : 0;
      z = variance > 0 ? (runs - expected) / Math.sqrt(variance) : 0;
    }
    return {
      runs: runs,
      n: n,
      nAbove: nAbove,
      nBelow: nBelow,
      expectedRuns: expected,
      zScore: z,
      transitionRatio: n > 1 ? transitions / (n - 1) : 0
    };
  }

  /** Arithmetic mean of the byte values. Ideal for uniform data: 127.5. */
  function meanByte(data) {
    var arr = toArray(data);
    if (arr.length === 0) return 0;
    var sum = 0;
    for (var i = 0; i < arr.length; i++) sum += arr[i];
    return sum / arr.length;
  }

  /** Histogram of byte values grouped into `bins` equal ranges (default 16). */
  function histogram(data, bins) {
    bins = bins || 16;
    var arr = toArray(data);
    var width = BYTE_VALUES / bins;
    var out = new Array(bins).fill(0);
    for (var i = 0; i < arr.length; i++) {
      var idx = Math.min(Math.floor(arr[i] / width), bins - 1);
      out[idx]++;
    }
    return out;
  }

  function verdict(n, entropy, chi2) {
    if (n < 256) {
      return 'Insufficient sample: collect at least 256 bytes before judging the quality of a source.';
    }
    if (entropy > 7.9 && chi2 > 180 && chi2 < 330) {
      return 'Excellent: entropy is close to the 8-bit maximum and the distribution is even — no obvious pattern detected in this sample.';
    }
    if (entropy > 7.5) {
      return 'Fair: entropy is decent, but the distribution is not ideal yet — test a larger sample for a more reliable picture.';
    }
    return 'Poor / skewed: the sample is small or visibly patterned — do not trust this source without further investigation.';
  }

  /** Run all checks over `data` and return them in one object. */
  function summarize(data) {
    var arr = toArray(data);
    var entropy = shannonEntropy(arr);
    var chi2 = chiSquareUniform(arr);
    return {
      n: arr.length,
      entropyBitsPerByte: entropy,
      chiSquare: chi2,
      meanByte: meanByte(arr),
      runs: runsTest(arr),
      histogram16: histogram(arr, 16),
      verdict: verdict(arr.length, entropy, chi2)
    };
  }

  var api = {
    shannonEntropy: shannonEntropy,
    chiSquareUniform: chiSquareUniform,
    runsTest: runsTest,
    meanByte: meanByte,
    histogram: histogram,
    summarize: summarize,
    IDEAL_MEAN: IDEAL_MEAN
  };

  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  } else {
    global.EntropyStats = api;
  }
})(typeof window !== 'undefined' ? window : globalThis);
