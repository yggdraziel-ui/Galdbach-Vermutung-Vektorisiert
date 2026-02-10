import time
import math
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ===================== SETUP =====================
CHECK_DEPTHS = [100, 500, 1000, 2000, 5000, 10000, 20000, 50000, 100000]
N_BENCH = 10**14  # Fixer Wert für konsistente Ops

# Miller Rabin
def is_prime_mr(n: int) -> bool:
    if n % 2 == 0: return n == 2
    d = n - 1
    r = 0
    while d % 2 == 0:
        d //= 2
        r += 1
    for a in [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37]:
        if a >= n: break
        x = pow(int(a), int(d), int(n))
        if x == 1 or x == n - 1: continue
        for _ in range(r - 1):
            x = pow(x, 2, int(n))
            if x == n - 1: break
        else: return False
    return True

# Primes
def get_primes_np(limit):
    sieve = np.ones(limit + 1, dtype=bool)
    sieve[:2] = False
    sieve[4::2] = False
    for i in range(3, int(math.isqrt(limit)) + 1, 2):
        if sieve[i]: sieve[i*i::2*i] = False
    return np.nonzero(sieve)[0]

print("Generiere Primzahlen...")
SMALL_PRIMES = get_primes_np(2_000_000) # Genug für Tiefe 100k
MOD_FILTERS = np.array([3, 5, 7, 11, 13, 17, 19, 23, 29, 31], dtype=np.int64)

# ===================== DURCHSATZ-TESTS =====================

def throughput_python(count):
    """Prüft stur die ersten 'count' Primzahlen."""
    primes_to_check = SMALL_PRIMES[:count]
    t0 = time.perf_counter()
    
    hits = 0
    for p in primes_to_check:
        # Simulations-Modus: Wir brechen NICHT ab, sondern zählen nur
        if is_prime_mr(N_BENCH - int(p)):
            hits += 1
            
    dt = time.perf_counter() - t0
    return dt * 1000

def throughput_vector(count):
    """Prüft die ersten 'count' Primzahlen im Block."""
    primes_to_check = SMALL_PRIMES[:count]
    t0 = time.perf_counter()
    
    # 1. Block Subtraktion
    q_batch = N_BENCH - primes_to_check
    
    # 2. Modulo Filter
    remainders = q_batch[:, np.newaxis] % MOD_FILTERS
    mask = np.all(remainders != 0, axis=1)
    
    # 3. Scalar Check survivors
    survivors = q_batch[mask]
    hits = 0
    for q in survivors:
        if is_prime_mr(int(q)):
            hits += 1
            
    dt = time.perf_counter() - t0
    return dt * 1000

# ===================== RUN =====================
results = []    
print(f"{'Depth (Primes)':<15} {'Py (ms)':<10} {'Vec (ms)':<10} {'Ratio (Py/Vec)'}")

for depth in CHECK_DEPTHS:
    if depth > len(SMALL_PRIMES): break
    
    t_py = throughput_python(depth)
    t_vec = throughput_vector(depth)
    
    ratio = t_py / t_vec
    
    print(f"{depth:<15} {t_py:<10.3f} {t_vec:<10.3f} {ratio:.2f}")
    results.append({"depth": depth, "py": t_py, "vec": t_vec})

df = pd.DataFrame(results)

# Plot
plt.figure()
plt.plot(df['depth'], df['py'], 'o-', label='Python Loop')
plt.plot(df['depth'], df['vec'], 's-', label='Vector Batch')
plt.xlabel('Search Depth (Number of Primes checked)')
plt.ylabel('Time (ms)')
plt.title('Throughput Analysis: When does Vectorization win?')
plt.legend()
plt.grid(True)
plt.savefig('throughput_analysis.png')
