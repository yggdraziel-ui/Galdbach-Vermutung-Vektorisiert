import time
import math
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ===================== Konfiguration & Erkenntnis =====================
# Erkenntnis aus vorherigem Lauf:
# Ab ca. 5*10^8 ist die vektorisierte Suche schneller.
# Hypothese: Bei sehr großen Zahlen (> 10^11) wird der Vorteil noch größer,
# da der Primzahltest für q = n - p teurer wird und das effiziente
# Vorfiltern (Aus sieben) mittels NumPy Vektorisierung noch mehr Zeit spart
# im Vergleich zur sequentiellen Python-Division.

# Wir prüfen Zahlen bis 10^13.
MAX_PRIME_CANDIDATE = 2_000_000  # Etwas erhöht für Sicherheit bei riesigen Zahlen

def get_primes_np(limit):
    sieve = np.ones(limit + 1, dtype=bool)
    sieve[:2] = False
    sieve[4::2] = False
    for i in range(3, int(math.isqrt(limit)) + 1, 2):
        if sieve[i]:
            sieve[i*i::2*i] = False
    return np.nonzero(sieve)[0]

print(f"Pre-computiere kleine Primzahlen bis {MAX_PRIME_CANDIDATE}...")
SMALL_PRIMES = get_primes_np(MAX_PRIME_CANDIDATE)
print(f"Anzahl kleiner Primzahlen: {len(SMALL_PRIMES)}")

# ===================== Primzahltest (Skalar) =====================

def is_prime(n: int) -> bool:
    """Standard scalar primality test."""
    if n < 2: return False
    if n == 2: return True
    if n % 2 == 0: return False
    
    # Kurze Checks für Speedup unten
    if n % 3 == 0: return n == 3
    if n % 5 == 0: return n == 5
    
    root = int(math.isqrt(n))
    # Wir nutzen hier Trial Division bis sqrt(n).
    # Bei n = 10^13 ist root ~ 3.16 * 10^6. Das dauert einen Moment in Python.
    d = 3
    step = 2
    while d <= root:
        if n % d == 0: return False
        d += step
    return True

# ===================== Strategien =====================

def strategy_python_linear(n):
    """
    Klassische iterative Suche: Prüft p=3, 5, 7... und jeweils is_prime(n-p).
    """
    t0 = time.perf_counter()
    limit = n // 2
    found = False
    checks = 0
    
    for p in SMALL_PRIMES:
        if p > limit: break
        q = n - p
        checks += 1
        if is_prime(q):
            found = True
            break
            
    return found, time.perf_counter() - t0, checks

def strategy_numpy_vector(n, batch_size=4096):
    """
    Vektorisierte Suche:
    1. Berechnet q = n - p_batch für 4096 Kandidaten
    2. Filtert q % kleine_primes != 0 (NumPy optimized)
    3. Prüft den Rest skalar
    """
    t0 = time.perf_counter()
    limit = n // 2
    found = False
    checks = 0 # Hard checks
    
    idx = 0
    total = len(SMALL_PRIMES)
    
    # Filter-Set für vektorisiertes Aussieben (die ersten paar Primes)
    # Je mehr wir hier nehmen, desto weniger Hard-Checks, aber desto mehr RAM/Compute für Modulo.
    # 3,5, ..., 29, 31 reicht oft gut.
    mod_filters = np.array([3, 5, 7, 11, 13, 17, 19, 23, 29, 31], dtype=np.int64)
    
    while idx < total:
        end = min(idx + batch_size, total)
        p_batch = SMALL_PRIMES[idx:end]
        
        if p_batch[0] > limit: break
        
        q_batch = n - p_batch
        
        # Vectorized Modulo Filter
        # Shape q: (B, 1), filters: (1, F) -> Broadcast (B, F)
        remainders = q_batch[:, np.newaxis] % mod_filters
        # Behalte nur die, wo KEIN Rest 0 ist (also durch keinen Filter teilbar)
        mask = np.all(remainders != 0, axis=1)
        
        candidates_indices = np.nonzero(mask)[0]
        
        for i in candidates_indices:
            q_val = int(q_batch[i])
            checks += 1
            if is_prime(q_val):
                found = True
                break
        
        if found: break
        idx += batch_size
        
    return found, time.perf_counter() - t0, checks

# ===================== Benchmark Runners =====================

def run_high_magnitude_bench():
    magnitudes = [
        10**11, 
        10**12, 
        10**13
        # 10**14 wird ohne Miller-Rabin langsam, 10^13 geht gerade noch mit Trial Division
    ]
    
    results = []
    print("\nStarte High-Magnitude Benchmark...")
    print(f"{'n':<15} {'Py (ms)':<12} {'Vec (ms)':<12} {'Ratio':<10} {'Checks (Py)':<12} {'Checks (Vec)'}")
    
    for mag in magnitudes:
        # Erzeuge Zufalls-Testzahlen in der Größenordnung
        # Wir testen 3 Zahlen pro Magnitude
        base_n = mag + 200000 # Offset damit wir nicht genau 10^12 haben (viele Faktoren)
        if base_n % 2 != 0: base_n += 1
        
        sub_results = []
        
        for i in range(3):
            current_n = base_n + (i * 1000)
            
            # Python
            found_py, t_py, c_py = strategy_python_linear(current_n)
            
            # Vector
            found_vec, t_vec, c_vec = strategy_numpy_vector(current_n)
            
            sub_results.append({
                "t_py": t_py * 1000, # ms
                "t_vec": t_vec * 1000, # ms
                "c_py": c_py,
                "c_vec": c_vec
            })
            
        # Median bilden
        med_py = np.median([r["t_py"] for r in sub_results])
        med_vec = np.median([r["t_vec"] for r in sub_results])
        avg_c_py = np.mean([r["c_py"] for r in sub_results])
        avg_c_vec = np.mean([r["c_vec"] for r in sub_results])
        
        ratio = med_py / med_vec if med_vec > 0 else 0.0
        
        print(f"{mag:<15} {med_py:<12.2f} {med_vec:<12.2f} {ratio:<10.2f} {avg_c_py:<12.1f} {avg_c_vec:.1f}")
        
        results.append({
            "n": mag,
            "py_ms": med_py,
            "vec_ms": med_vec,
            "ratio": ratio
        })
        
    return pd.DataFrame(results)

if __name__ == "__main__":
    df = run_high_magnitude_bench()
    
    plt.figure(figsize=(10, 6))
    plt.plot(df['n'], df['py_ms'], 'o-', label='Python Linear')
    plt.plot(df['n'], df['vec_ms'], 's-', label='Vectorized (NumPy)')
    plt.xscale('log')
    plt.yscale('log')
    plt.title('High-Magnitude Check: Goldbach Verification 10^11 to 10^13')
    plt.ylabel('Runtime (ms)')
    plt.xlabel('n')
    plt.legend()
    plt.grid(True, which="both", alpha=0.3)
    plt.savefig('bench_high_magnitude.png')
    print("\nGrafik gespeichert: bench_high_magnitude.png")
