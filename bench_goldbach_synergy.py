import time
import math
from typing import Tuple, Optional, List, Dict
import matplotlib.pyplot as plt
import csv
import numpy as np

# ===================== Pre-Compute für Vektorisierung =====================

def get_primes_up_to_np(limit):
    """Sieve of Eratosthenes using NumPy."""
    sieve = np.ones(limit + 1, dtype=bool)
    sieve[:2] = False
    sieve[4::2] = False
    for i in range(3, int(math.isqrt(limit)) + 1, 2):
        if sieve[i]:
            sieve[i*i::2*i] = False
    return np.nonzero(sieve)[0]

# Pre-compute globally for fairness
MAX_PRIME_CANDIDATE = 1_000_000
SMALL_PRIMES_NP = get_primes_up_to_np(MAX_PRIME_CANDIDATE)

# ===================== Primzahltest =====================

def is_prime(n: int) -> bool:
    """Einfacher Primzahltest, ausreichend für Struktur- und Benchmark-Experimente."""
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
    """Wrapper, um Aufrufe des Primzahltests mitzuzählen."""
    def __init__(self):
        self.count = 0

    def reset(self):
        self.count = 0

    def test(self, n: int) -> bool:
        self.count += 1
        return is_prime(n)


prime_counter = PrimeCounter()

# ===================== Methode A: Symmetrische Vektorsuche =====================

def goldbach_symmetric(n: int, max_k_steps: int = 10_000) -> Tuple[Optional[Tuple[int, int]], Dict]:
    """
    Methode A:
    Suche Goldbach-Paare symmetrisch um n/2:
    (m-k, m+k) mit k = 1,3,5,...
    """
    assert n % 2 == 0 and n > 2
    prime_counter.reset()
    t0 = time.perf_counter()

    m = n // 2
    found_pair = None
    steps = 0

    for i in range(max_k_steps):
        k = 2 * i + 1
        p = m - k
        q = m + k
        if p < 2:
            break
        if prime_counter.test(p) and prime_counter.test(q):
            found_pair = (p, q)
            steps = i + 1
            break

    t1 = time.perf_counter()
    stats = {
        "method": "symmetric",
        "n": n,
        "found": found_pair is not None,
        "pair": found_pair,
        "steps": steps,                     # Vektorschritte
        "prime_tests": prime_counter.count, # Primzahltests
        "time_sec": t1 - t0,                # Laufzeit
    }
    return found_pair, stats

# ===================== Methode B: von kleinen Primzahlen hoch =====================

def goldbach_from_small(n: int, max_p: Optional[int] = None) -> Tuple[Optional[Tuple[int, int]], Dict]:
    """
    Methode B:
    p = 3,5,7,... bis n/2 oder max_p, jeweils q = n-p prüfen.
    """
    assert n % 2 == 0 and n > 2
    prime_counter.reset()
    t0 = time.perf_counter()

    limit = n // 2 if max_p is None else min(max_p, n // 2)
    found_pair = None
    steps = 0

    p = 3
    while p <= limit:
        if prime_counter.test(p):
            q = n - p
            if prime_counter.test(q):
                found_pair = (p, q)
                break
        p += 2
        steps += 1

    t1 = time.perf_counter()
    stats = {
        "method": "from_small",
        "n": n,
        "found": found_pair is not None,
        "pair": found_pair,
        "steps": steps,
        "prime_tests": prime_counter.count,
        "time_sec": t1 - t0,
    }
    return found_pair, stats

# ===================== Methode B (Vektorisiert): Schneller Fallback =====================

def goldbach_from_small_vectorized(n: int, batch_size=1000) -> Tuple[Optional[Tuple[int, int]], Dict]:
    """
    Methode B (Vektorisiert):
    Prüft kleine Primzahlen in Batches mittels NumPy.
    """
    assert n % 2 == 0 and n > 2
    prime_counter.reset() # Für Statistik hier eher "Hard Checks" relevant
    t0 = time.perf_counter()
    
    limit = n // 2
    found_pair = None
    steps = 0
    hard_checks = 0
    
    idx = 0
    total_primes = len(SMALL_PRIMES_NP)
    
    while idx < total_primes:
        end_idx = min(idx + batch_size, total_primes)
        p_batch = SMALL_PRIMES_NP[idx:end_idx]
        
        # Limit check
        if p_batch[0] > limit:
            break
        if p_batch[-1] > limit:
            p_batch = p_batch[p_batch <= limit]
            
        q_batch = n - p_batch
        
        # Vectorized pre-filter (Modulo small primes)
        # Filters: 3, 5, 7, ... (except 2 which is handled)
        # Note: If q is small, modulo might be 0 if q == filter, but q is usually large.
        filters = [3, 5, 7, 11, 13, 17, 19, 23]
        mask = np.ones(len(q_batch), dtype=bool)
        for f in filters:
            mask &= (q_batch % f != 0)
            
        candidates_indices = np.nonzero(mask)[0]
        
        # Hard check remaining
        for local_idx in candidates_indices:
            q_val = int(q_batch[local_idx])
            hard_checks += 1
            if prime_counter.test(q_val):
                found_pair = (int(p_batch[local_idx]), q_val)
                break
        
        steps += 1 # Count batch as a "macro step"
        
        if found_pair:
            break
            
        idx += batch_size

    t1 = time.perf_counter()
    stats = {
        "method": "from_small_vec",
        "n": n,
        "found": found_pair is not None,
        "pair": found_pair,
        "steps": steps, # Batches processed
        "prime_tests": hard_checks, # Only hard scalar checks recorded
        "time_sec": t1 - t0,
    }
    return found_pair, stats

# ===================== Methode C: Synergie (Twin -> symmetrisch -> klein) =====================

def goldbach_synergy(n: int,
                     max_k_steps: int = 10_000,
                     max_p: Optional[int] = None,
                     use_vectorized_fallback: bool = False) -> Tuple[Optional[Tuple[int, int]], Dict]:
    """
    Synergie-Strategie:
    1. Twin-Check (p, p+2).
    2. Symmetrische Vektorsuche (Methode A).
    3. Fallback von klein nach groß (Methode B oder B_vec).
    """
    assert n % 2 == 0 and n > 2
    total_prime_tests = 0
    t0 = time.perf_counter()

    # 1) Twin-Check
    twin_pair = None
    prime_counter.reset()
    if (n - 2) % 2 == 0:
        p = (n - 2) // 2
        if p >= 2 and prime_counter.test(p) and prime_counter.test(p + 2):
            twin_pair = (p, p + 2)
    total_prime_tests += prime_counter.count
    if twin_pair is not None:
        t1 = time.perf_counter()
        return twin_pair, {
            "method": "synergy_vec(twin)" if use_vectorized_fallback else "synergy(twin)",
            "n": n,
            "found": True,
            "pair": twin_pair,
            "steps": 1,
            "prime_tests": total_prime_tests,
            "time_sec": t1 - t0,
        }

    # 2) Symmetrische Suche (A)
    pair_A, stats_A = goldbach_symmetric(n, max_k_steps=max_k_steps)
    total_prime_tests += stats_A["prime_tests"]
    if pair_A is not None:
        t1 = time.perf_counter()
        stats_A.update({
            "method": "synergy_vec(sym_only)" if use_vectorized_fallback else "synergy(sym_only)",
            "prime_tests": total_prime_tests,
            "time_sec": t1 - t0,
        })
        return pair_A, stats_A

    # 3) Fallback (B)
    if use_vectorized_fallback:
        pair_B, stats_B = goldbach_from_small_vectorized(n)
        method_label = "synergy_vec(sym_then_vec)"
    else:
        pair_B, stats_B = goldbach_from_small(n, max_p=max_p)
        method_label = "synergy(sym_then_small)"
        
    total_prime_tests += stats_B["prime_tests"]
    t1 = time.perf_counter()
    stats_B.update({
        "method": method_label,
        "prime_tests": total_prime_tests,
        "time_sec": t1 - t0,
    })
    return pair_B, stats_B

# ===================== Benchmark über kombinierte Bereiche =====================


def run_synergy_bench(ranges: List[Tuple[int, int, int]]) -> List[Dict]:
    """
    ranges: Liste von (start, end, step), z.B.:
      [(10**6, 10**6+2000, 2), (10**7, 10**7+2000, 2), ...]

    Für jede gerade Zahl n in diesen Bereichen werden getestet:
      - Methode A (symmetric)
      - Methode B (from_small)
      - Methode C (synergy)
    Ergebnis: eine Liste von Messpunkten (ein Dict pro Methodenaufruf).
    """
    results: List[Dict] = []
    print(f"Starte Benchmark für {len(ranges)} Bereiche...")
    for start, end, step in ranges:
        print(f"  Untersuche Bereich [{start}, {end}].")
        for n in range(start, end, step):
            if n % 2 != 0 or n <= 2:
                continue

            # Methode A
            _, stats_A = goldbach_symmetric(n)
            results.append(stats_A)

            # Methode B
            _, stats_B = goldbach_from_small(n)
            results.append(stats_B)

            # Methode C (Original Python fallback)
            _, stats_C = goldbach_synergy(n, use_vectorized_fallback=False)
            results.append(stats_C)
            
            # Methode D (Vectorized fallback)
            _, stats_D = goldbach_synergy(n, use_vectorized_fallback=True)
            results.append(stats_D)
            
    print("Benchmark abgeschlossen.")
    return results

# ===================== Visualisierung: nach n und nach Iteration =====================

def visualize_synergy(results: List[Dict]):
    """
    Plots:

    1) Laufzeit vs. n (wie bisher) für einen Überblick.
    2) Laufzeit vs. Iteration (Aufrufnummer) – jede Methode als Kurve.
    """

    methods = ["symmetric", "from_small",
               "synergy(twin)", "synergy(sym_only)", "synergy(sym_then_small)", "synergy_vec(sym_then_vec)"]

    # Daten für n-basierten Plot
    by_method = {m: {"n": [], "time_ms": [], "prime_tests": []} for m in methods}

    # Daten für iterativen Plot (x = Aufruf-Index pro Methode)
    iterative = {m: {"iter": [], "time_ms": []} for m in methods}
    counters = {m: 0 for m in methods}

    for r in results:
        m = r["method"]
        if m not in by_method:
            continue

        # Daten nach n
        by_method[m]["n"].append(r["n"])
        by_method[m]["time_ms"].append(r["time_sec"] * 1000.0)
        by_method[m]["prime_tests"].append(r["prime_tests"])

        # Daten nach Iteration
        counters[m] += 1
        iterative[m]["iter"].append(counters[m])
        iterative[m]["time_ms"].append(r["time_sec"] * 1000.0)

    # Plot 1: Laufzeiten vs. n
    plt.figure(figsize=(10, 5))
    for m in methods:
        if by_method[m]["n"]:
            plt.plot(by_method[m]["n"], by_method[m]["time_ms"], '.', linestyle='-', label=m)
    plt.xlabel("n")
    plt.ylabel("Laufzeit [ms]")
    plt.title("Laufzeiten vs. n: Einzelmethoden vs. Synergie")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.savefig('synergy_plot_1_time_n.png')
    print("Plot gespeichert: synergy_plot_1_time_n.png")
    # plt.show()

    # Plot 2: Primzahltests vs. n
    plt.figure(figsize=(10, 5))
    for m in methods:
        if by_method[m]["n"]:
            plt.plot(by_method[m]["n"], by_method[m]["prime_tests"], '.', linestyle='-', label=m)
    plt.xlabel("n")
    plt.ylabel("Anzahl Primzahltests")
    plt.title("Primzahltests vs. n: Einzelmethoden vs. Synergie")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.savefig('synergy_plot_2_tests_n.png')
    print("Plot gespeichert: synergy_plot_2_tests_n.png")
    # plt.show()

    # Plot 3: Laufzeit vs. Iteration für jede Methode
    plt.figure(figsize=(10, 5))
    for m in methods:
        if iterative[m]["iter"]:
            plt.plot(iterative[m]["iter"], iterative[m]["time_ms"], '.', linestyle='-', label=m)
    plt.xlabel("Iteration (Aufrufnummer je Methode)")
    plt.ylabel("Laufzeit [ms]")
    plt.title("Laufzeit über Iterationen: Methoden im direkten Vergleich")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.savefig('synergy_plot_3_time_iter.png')
    print("Plot gespeichert: synergy_plot_3_time_iter.png")
    # plt.show()

# ===================== CSV-Export =====================

def export_results_csv(results: List[Dict], filename: str = "goldbach_synergy_benchmark.csv"):
    """
    Schreibt Messdaten in eine CSV-Datei für Dokumentation / weitere Auswertung.
    """
    with open(filename, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["n", "method", "time_sec", "prime_tests", "steps", "p", "q"])
        for r in results:
            p, q = (r["pair"] if r["pair"] is not None else (None, None))
            w.writerow([r["n"], r["method"], r["time_sec"],
                        r["prime_tests"], r["steps"], p, q])

# ===================== Hauptprogramm =====================

if __name__ == "__main__":
    # Zahlenbereiche, in denen alle Methoden gemessen werden
    ranges = [
        (10**6, 10**6 + 2000, 2),
        (10**7, 10**7 + 2000, 2),
        (10**8, 10**8 + 2000, 2),
    ]

    # Benchmark ausführen
    results = run_synergy_bench(ranges)

    # CSV für Dokumentation
    export_results_csv(results, "goldbach_synergy_benchmark.csv")
    print(f"CSV gespeichert: goldbach_synergy_benchmark.csv")

    # Visualisierung:
    # - vs. n
    # - vs. Iteration (Aufrufnummer)
    visualize_synergy(results)
