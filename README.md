# entropy-stats-suite

Small, dependency-free statistics for sanity-checking samples of random
bytes: **Shannon entropy**, a **chi-square uniformity test**, a **runs test**,
the **byte mean**, and a **16-bin histogram** — in both Python and JavaScript,
with identical functions, thresholds, and verdicts.

## Why this exists

This suite grew out of **Lampu Lava Digital** ("Digital Lava Lamp"), an
educational project inspired by **Lavarand** — Cloudflare's famous wall of
100 lava lamps in San Francisco, whose chaotic, never-repeating motion is
photographed and turned into entropy for real encryption keys. Our digital
version harvests timing jitter, user interaction noise, and the browser
CSPRNG into an entropy pool, generates passwords and giveaway draws from it,
and shows these exact statistics live on its dashboard so anyone can see —
not just trust — that the output has no obvious pattern.

Live tools built on the same ideas:

- **Password generator & strength checker** —
  https://airdropterverifikasi.com/generator-password
- **Giveaway winner picker** (with a public fairness proof for every draw) —
  https://airdropterverifikasi.com/giveaway-picker

## What the numbers mean

| Check | Ideal for random bytes | What it catches |
| --- | --- | --- |
| Shannon entropy | close to 8.0000 bits/byte | repeated or predictable values |
| Chi-square (df = 255) | ≈ 255 (healthy ≈ 200–310) | skewed value distribution |
| Runs test (z-score) | \|z\| ≲ 2, transitions ≈ 50% | drift, alternation, "stickiness" |
| Mean byte value | 127.5 | bias toward low or high values |
| Histogram (16 bins) | all bins roughly equal | localised bumps and holes |

## Usage — Python

```python
import secrets
from entropy_stats import summarize

sample = secrets.token_bytes(4096)
report = summarize(sample)
print(report["entropy_bits_per_byte"])  # e.g. 7.9548
print(report["chi_square"])             # e.g. 252.2
print(report["verdict"])                # plain-language verdict
```

Or run the demo:

```bash
python3 demo.py
python3 -m unittest -v   # known-value test suite
```

## Usage — JavaScript (Node.js and browser)

```js
const E = require('./entropy_stats.js');        // Node
// browser: window.EntropyStats after loading the file

const sample = crypto.getRandomValues(new Uint8Array(4096));
const report = E.summarize(sample);
console.log(report.entropyBitsPerByte, report.chiSquare, report.verdict);
```

## Honest limitations

Statistics **describe a sample**; they do not certify a source as "truly
random". A sample can pass every check here and still come from a weak or
predictable generator — these tests only rule out *obvious* patterns. Real
assurance comes from the source itself: use your operating system's CSPRNG
(`secrets` / `os.urandom` in Python, `crypto.getRandomValues` in the
browser), and **never use a homemade RNG for seed phrases, private keys, or
anything security-critical**.

## Ringkasan (Bahasa Indonesia)

Suite ini lahir dari proyek **Lampu Lava Digital**, versi edukasi dari
Lavarand milik Cloudflare — dinding lampu lava yang gerakannya yang kacau
diubah menjadi entropi untuk enkripsi. Fungsinya sederhana: memeriksa sampel
byte acak dengan lima uji statistik dasar (entropi Shannon, chi-square, runs
test, rata-rata byte, dan histogram) lalu memberi vonis dalam bahasa yang
mudah dipahami. Tersedia dalam Python dan JavaScript, tanpa dependensi.

Contoh cepat:

```bash
python3 demo.py   # hasilkan 4.096 byte acak dan cetak semua statistiknya
```

Ingat batas jujurnya: statistik hanya **mendeskripsikan sampel** — lolos uji
bukan berarti sumbernya tersertifikasi "acak sempurna". Untuk hal penting
seperti seed phrase dan kunci privat, selalu pakai CSPRNG bawaan sistem
operasi, jangan pernah pakai generator acak buatan sendiri.

Tool live yang memakai ide yang sama:
https://airdropterverifikasi.com/generator-password dan
https://airdropterverifikasi.com/giveaway-picker

## License

MIT — see [LICENSE](LICENSE). © Digitalis.
