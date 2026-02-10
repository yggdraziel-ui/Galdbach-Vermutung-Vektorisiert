import time
import math
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ===================== Pre-Computation =====================

# Wir brauchen genügend kleine Primzahlen für den "from_small" Ansatz.
# 1 Million reicht, um alle n < 10^12 (grob) im "from_small" abzudecken, 
# da statistisch extrem früh ein Partner gefunden wird (oft p < 1000).
MAX_PRIME_CANDIDATE = 1_000_000

def get_primes_np(limit):
    sieve = np.ones(limit + 1, dtype=bool)
    sieve[:2] = False
    sieve[4::2] = False
    for i in range(3, int(math.isqrt(limit)) + 1, 2):
        if sieve[i]:
            sieve[i*i::2*i] = False
    return np.nonzero(sieve)[0]

SMALL_PRIMES = get_primes_np(MAX_PRIME_CANDIDATE)

# Scalar check for large numbers
def is_prime(n: int) -> bool:
    if n < 2: return False
    if n == 2: return True
    if n % 2 == 0: return False
    # Speedup: mod 3, 5, 7 fast check
    if n % 3 == 0: return n == 3
    if n % 5 == 0: return n == 5
    
    root = int(math.isqrt(n))
    # Step 6 pattern (skip multiples of 2 and 3) could be used, but step 2 is okay here
    d = 3
    while d <= root:
        if n % d == 0: return False
        d += 2
    return True

# ===================== Strategien =====================

def strategy_1_twin_center(n):
    """
    Prüft nur die unmittelbare Umgebung von n/2.
    Kosten: Praktisch 0.
    Rückgabe: (found, time_sec)
    """
    t0 = time.perf_counter()
    half = n // 2
    
    # Check n/2 (if n/2 is prime, then n = n/2 + n/2)
    if is_prime(half):
        return True, time.perf_counter() - t0
        
    # Check n/2 - 1 and n/2 + 1 (Twin check center)
    # n = (n/2 - k) + (n/2 + k). If k=1 not prime?
    # Goldbach pair is p+q=n. 
    # If p,q are twins around n/2? p = n/2 - k, q = n/2 + k.
    # Smallest scan: k=1, 2, ...
    
    # Limitieren wir das auf sehr wenige Schritte für den "Quick Check"
    # Sagen wir max 100 Schritte um die Mitte.
    found = False
    stats_p_checks = 0
    
    for k in range(1, 100): 
        # Symmetrische Suche (Schritt 1 des "Standard"-Verfahrens, aber limitiert)
        p = half - k
        q = half + k
        if is_prime(p) and is_prime(q):
            found = True
            break
            
    return found, time.perf_counter() - t0

def strategy_2_small_python(n):
    """
    Klassische Schleife über kleine Primzahlen.
    """
    t0 = time.perf_counter()
    limit = n // 2
    found = False
    
    for p in SMALL_PRIMES:
        if p > limit: break
        q = n - p
        if is_prime(q):
            found = True
            break
            
    return found, time.perf_counter() - t0

def strategy_3_vector_numpy(n, batch_size=2048):
    """
    Vektorisierte Suche von unten.
    Nutzt 'broadcasting' und 'bool masking' um teure is_prime Aufrufe zu sparen.
    """
    t0 = time.perf_counter()
    limit = n // 2
    found = False
    
    idx = 0
    total = len(SMALL_PRIMES)
    
    # Pre-define filters for modulo check
    mod_filters = np.array([3, 5, 7, 11, 13, 17, 19, 23, 29, 31])
    
    while idx < total:
        # Batch holen
        end = min(idx + batch_size, total)
        p_batch = SMALL_PRIMES[idx:end]
        
        if p_batch[0] > limit: break
        
        # q berechnen
        q_batch = n - p_batch
        
        # 1. Schneller Modulo-Filter im Vektor
        # Wir wollen q % f != 0 für alle Filter f
        # q[:, None] % filters[None, :] erzeugt (batch, filters) Matrix
        # np.all( ... != 0, axis=1) gibt Maske, welche Kandidaten potentiell prim sind
        
        # Broadcasting-Trick:
        # q_batch ist (N,), mod_filters ist (M,)
        # Reshape q to (N, 1) to broadcast against (M,)
        remainders = q_batch[:, np.newaxis] % mod_filters
        mask = np.all(remainders != 0, axis=1)
        
        candidates_indices = np.nonzero(mask)[0]
        
        # 2. Hard Check für die verbleibenden
        for i in candidates_indices:
            q_val = int(q_batch[i])
            if is_prime(q_val):
                found = True
                break
        
        if found: break
        idx += batch_size
        
    return found, time.perf_counter() - t0

# ===================== Benchmark =====================

def run_scaling_benchmark():
    # Wir testen exponentiell wachsende n, jetzt bis in den Milliardenbereich
    magnitudes = [
        10**8, 
        5*10**8, 
        10**9,
        2*10**9, 
        5*10**9,
        # Optional, wenn genug RAM/Zeit: 
        10**10 
    ]
    
    results = []
    
    print(f"Benchmark gestartet: {len(magnitudes)} Messpunkte.")
    print(f"{'n':<12} {'Twin (µs)':<12} {'Py (µs)':<12} {'Vec (µs)':<12} {'Winner'}")
    
    for mag in magnitudes:
        # Wir nehmen eine gerade Zahl nahe an der Magnitude
        n = int(mag)
        if n % 2 != 0: n += 1
        
        # Wir mitteln über 3 verschiedene n in der Nähe, um Ausreißer (z.B. sofortiger Treffer) zu glätten
        # n, n+200, n+400
        
        times_twin = []
        times_py = []
        times_vec = []
        
        current_n = n
        reps = 3
        for _ in range(reps):
            # Twin Check
            found, t = strategy_1_twin_center(current_n)
            times_twin.append(t * 1e6) # in µs
            
            # Python
            found, t = strategy_2_small_python(current_n)
            times_py.append(t * 1e6)
            
            # Vector
            found, t = strategy_3_vector_numpy(current_n)
            times_vec.append(t * 1e6)
            
            current_n += 200 # Nächste Zahl
            
        avg_twin = np.median(times_twin)
        avg_py = np.median(times_py)
        avg_vec = np.median(times_vec)
        
        # Winner ermitteln (Twin ignorieren wir hier, da er "zu oft" fehlschlägt, wir vergleichen Py vs Vec)
        winner = "Vec" if avg_vec < avg_py else "Py"
        ratio = avg_py / avg_vec if avg_vec > 0 else 0
        
        print(f"{n:<12} {avg_twin:<12.1f} {avg_py:<12.1f} {avg_vec:<12.1f} {winner} (x{ratio:.1f})")
        
        results.append({
            "n": n,
            "twin_us": avg_twin,
            "py_us": avg_py,
            "vec_us": avg_vec,
            "ratio": ratio
        })
        
    return pd.DataFrame(results)

if __name__ == "__main__":
    df = run_scaling_benchmark()
    
    # Plotting
    plt.figure(figsize=(10, 6))
    plt.plot(df["n"], df["py_us"], 'o-', label="Python (from_small)")
    plt.plot(df["n"], df["vec_us"], 's-', label="NumPy Vectorized")
    # Twin ist oft extrem klein oder groß (failed), wir plotten es als Referenz gestrichelt
    plt.plot(df["n"], df["twin_us"], 'x--', label="Twin Center Check", alpha=0.5)
    
    plt.xscale("log")
    plt.yscale("log")
    plt.xlabel("n")
    plt.ylabel("Laufzeit (Mikrosekunden)")
    plt.title("Goldbach Strategie-Vergleich: Ab wann lohnt sich Vektorisierung?")
    plt.legend()
    plt.grid(True, which="both", ls="-", alpha=0.3)
    plt.savefig("final_synergy_scaling.png")
    print("\nGrafik gespeichert: final_synergy_scaling.png")
