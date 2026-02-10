import time
import math
import argparse
import csv
import sys
from typing import Tuple, Optional, Dict, List

try:
    import matplotlib.pyplot as plt
except Exception:
    plt = None
try:
    import numpy as np
except Exception:
    np = None

# ---------- Primzahltest (einfach, geeignet für erste Experimente) ----------
def is_prime(n: int) -> bool:
    if n < 2:
        return False
    if n % 2 == 0:
        return n == 2
    r = int(math.isqrt(n))
    d = 3
    while d <= r:
        if n % d == 0:
            return False
        d += 2
    return True

class PrimeCounter:
    def __init__(self):
        self.count = 0
    def reset(self):
        self.count = 0
    def test(self, n: int) -> bool:
        self.count += 1
        return is_prime(n)

prime_counter = PrimeCounter()

# ---------- Methode A: symmetrische Vektorsuche ----------
def goldbach_symmetric(n: int, max_k_steps: int = 10_000) -> Dict:
    assert n % 2 == 0 and n > 2
    prime_counter.reset()
    t0 = time.perf_counter()

    m = n // 2
    found_pair = None

    for i in range(max_k_steps):
        k = 2 * i + 1
        p = m - k
        q = m + k
        if p < 2:
            break
        if prime_counter.test(p) and prime_counter.test(q):
            found_pair = (p, q)
            break

    t1 = time.perf_counter()
    return {"method": "symmetric", "n": n, "time": t1 - t0, "prime_checks": prime_counter.count, "pair": found_pair}

# ---------- Methode B: lineare Suche von kleinen Primzahlen aufwärts ----------
def goldbach_linear(n: int, max_p: Optional[int] = None) -> Dict:
    assert n % 2 == 0 and n > 2
    prime_counter.reset()
    t0 = time.perf_counter()

    limit = n // 2 if max_p is None else min(max_p, n // 2)
    found_pair = None
    p = 2
    while p <= limit:
        if prime_counter.test(p):
            if prime_counter.test(n - p):
                found_pair = (p, n - p)
                break
        p += 1 if p == 2 else 2

    t1 = time.perf_counter()
    return {"method": "linear", "n": n, "time": t1 - t0, "prime_checks": prime_counter.count, "pair": found_pair}

# ---------- Methode C: Erstelle Sieb und nutze Mengen-Lookup ----------
def sieve_primes(limit: int) -> List[int]:
    if limit < 2:
        return []
    bs = bytearray(b"\x01") * (limit + 1)
    bs[0:2] = b"\x00\x00"
    for p in range(2, int(math.isqrt(limit)) + 1):
        if bs[p]:
            step = p
            start = p * p
            bs[start:limit+1:step] = b"\x00" * ((limit - start)//step + 1)
    return [i for i, v in enumerate(bs) if v]

def goldbach_sieve(n: int) -> Dict:
    assert n % 2 == 0 and n > 2
    t0 = time.perf_counter()
    try:
        primes = sieve_primes(n)
    except MemoryError:
        return {"method": "sieve", "n": n, "time": float('inf'), "prime_checks": None, "pair": None, "error": "MemoryError"}

    s = set(primes)
    found_pair = None
    for p in primes:
        if p > n // 2:
            break
        if (n - p) in s:
            found_pair = (p, n - p)
            break

    t1 = time.perf_counter()
    # prime_checks is not meaningful here (we didn't call is_prime repeatedly)
    return {"method": "sieve", "n": n, "time": t1 - t0, "prime_checks": None, "pair": found_pair}

# ---------- Numpy-basierte Methoden (vektorisiert) ----------
def goldbach_numpy_sieve(n: int) -> Dict:
    if np is None:
        return {"method": "numpy_sieve", "n": n, "time": float('inf'), "prime_checks": None, "pair": None, "error": "numpy_missing"}
    t0 = time.perf_counter()
    try:
        arr = np.ones(n + 1, dtype=bool)
        arr[:2] = False
        r = int(math.isqrt(n))
        for p in range(2, r + 1):
            if arr[p]:
                arr[p * p:n + 1:p] = False
        half = n // 2
        indices = np.nonzero(arr[:half + 1])[0]
        found_pair = None
        if indices.size > 0:
            partners = arr[n - indices]
            mask = partners
            if mask.any():
                p = int(indices[mask][0])
                found_pair = (p, int(n - p))
    except MemoryError:
        return {"method": "numpy_sieve", "n": n, "time": float('inf'), "prime_checks": None, "pair": None, "error": "MemoryError"}
    t1 = time.perf_counter()
    return {"method": "numpy_sieve", "n": n, "time": t1 - t0, "prime_checks": None, "pair": found_pair}

def goldbach_numpy_symmetric(n: int, max_k_steps: int = 100_000) -> Dict:
    if np is None:
        return {"method": "numpy_symmetric", "n": n, "time": float('inf'), "prime_checks": None, "pair": None, "error": "numpy_missing"}
    t0 = time.perf_counter()
    try:
        arr = np.ones(n + 1, dtype=bool)
        arr[:2] = False
        r = int(math.isqrt(n))
        for p in range(2, r + 1):
            if arr[p]:
                arr[p * p:n + 1:p] = False
        m = n // 2
        ks = np.arange(1, max_k_steps * 2, 2)
        p_vals = m - ks
        valid = p_vals >= 2
        p_vals = p_vals[valid].astype(int)
        q_vals = (m + ks[valid]).astype(int)
        if p_vals.size == 0:
            found_pair = None
        else:
            mask = arr[p_vals] & arr[q_vals]
            if mask.any():
                idx = int(np.nonzero(mask)[0][0])
                p = int(p_vals[idx])
                found_pair = (p, int(n - p))
            else:
                found_pair = None
    except MemoryError:
        return {"method": "numpy_symmetric", "n": n, "time": float('inf'), "prime_checks": None, "pair": None, "error": "MemoryError"}
    t1 = time.perf_counter()
    return {"method": "numpy_symmetric", "n": n, "time": t1 - t0, "prime_checks": None, "pair": found_pair}

# ---------- Benchmark-Funktion ----------
def benchmark(ns: List[int], reps: int = 1, max_k_steps: int = 100_000) -> List[Dict]:
    results = []
    for n in ns:
        if n % 2 == 1:
            n = n + 1  # make even
        for r in range(reps):
            # symmetric
            try:
                res = goldbach_symmetric(n, max_k_steps=max_k_steps)
            except Exception as e:
                res = {"method": "symmetric", "n": n, "time": float('inf'), "prime_checks": None, "pair": None, "error": str(e)}
            results.append(res)

            # linear
            try:
                res = goldbach_linear(n)
            except Exception as e:
                res = {"method": "linear", "n": n, "time": float('inf'), "prime_checks": None, "pair": None, "error": str(e)}
            results.append(res)

            # sieve
            try:
                res = goldbach_sieve(n)
            except Exception as e:
                res = {"method": "sieve", "n": n, "time": float('inf'), "prime_checks": None, "pair": None, "error": str(e)}
            results.append(res)

            # numpy_sieve
            try:
                res = goldbach_numpy_sieve(n)
            except Exception as e:
                res = {"method": "numpy_sieve", "n": n, "time": float('inf'), "prime_checks": None, "pair": None, "error": str(e)}
            results.append(res)

            # numpy_symmetric
            try:
                res = goldbach_numpy_symmetric(n, max_k_steps=max_k_steps)
            except Exception as e:
                res = {"method": "numpy_symmetric", "n": n, "time": float('inf'), "prime_checks": None, "pair": None, "error": str(e)}
            results.append(res)

        # flush to stdout for progress
        print(f"n={n} done")
        sys.stdout.flush()
    return results

def save_csv(results: List[Dict], path: str) -> None:
    keys = ["method", "n", "time", "prime_checks", "pair", "error"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for row in results:
            # ensure keys exist
            out = {k: row.get(k) for k in keys}
            w.writerow(out)

def plot_results(results: List[Dict], out_png: str = "bench_goldbach.png") -> None:
    if plt is None:
        print("matplotlib nicht verfügbar; überspringe Plot")
        return
    # group by method and compute median/mean per n
    import statistics
    data = {}
    for r in results:
        method = r["method"]
        n = r["n"]
        t = r.get("time", float('inf'))
        data.setdefault(method, {}).setdefault(n, []).append(t)

    plt.figure(figsize=(8, 5))
    for method, ndict in data.items():
        xs = sorted(ndict.keys())
        ys = [statistics.median([v for v in ndict[x] if v is not None and v != float('inf')]) if any(v is not None and v != float('inf') for v in ndict[x]) else float('nan') for x in xs]
        plt.plot(xs, ys, marker='o', label=method)

    plt.xscale('log')
    plt.yscale('log')
    plt.xlabel('n (log)')
    plt.ylabel('Zeit in Sekunden (median)')
    plt.legend()
    plt.grid(True, which='both', ls='--', lw=0.5)
    plt.tight_layout()
    plt.savefig(out_png)
    print(f"Plot gespeichert: {out_png}")

def geometric_ns(exponents: List[int], multipliers: List[int] = [1, 2, 5]) -> List[int]:
    ns = []
    for e in exponents:
        base = 10 ** e
        for m in multipliers:
            val = int(base * m)
            ns.append(val)
    return sorted(set(ns))

def parse_args():
    p = argparse.ArgumentParser(description="Benchmark: Goldbach-Methoden vergleichen")
    p.add_argument('--exponents', nargs='+', type=int, default=[6, 7, 8], help='Exponenten (z.B. 6 8 10 für 10^6,10^8,10^10)')
    p.add_argument('--reps', type=int, default=1, help='Wiederholungen pro n')
    p.add_argument('--out-csv', type=str, default='bench_goldbach.csv')
    p.add_argument('--out-png', type=str, default='bench_goldbach.png')
    p.add_argument('--max-k', type=int, default=100_000, help='max Schritte für symmetrische Suche')
    return p.parse_args()

def main():
    args = parse_args()
    ns = geometric_ns(args.exponents)
    print(f"Benchmark n-Werte: {ns}")
    results = benchmark(ns, reps=args.reps, max_k_steps=args.max_k)
    save_csv(results, args.out_csv)
    print(f"Ergebnisse gespeichert in: {args.out_csv}")
    plot_results(results, args.out_png)

if __name__ == '__main__':
    main()
