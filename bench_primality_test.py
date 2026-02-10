import time
import math
import random

# ===================== KANDIDATEN =====================
# Eine große Primzahl nahe 10^13 und 10^14
# 9999999999971 ist Prim (nahe 10^13)
CANDIDATE_13 = 9999999999971
# 99999999999973 ist Prim (nahe 10^14)
CANDIDATE_14 = 99999999999973

# ===================== METHODE 1: Trial Division =====================
def is_prime_trial(n: int) -> bool:
    if n % 2 == 0: return n == 2
    root = int(math.isqrt(n))
    d = 3
    while d <= root:
        if n % d == 0: return False
        d += 2
    return True

# ===================== METHODE 2: Miller-Rabin (Deterministisch) =====================
def is_prime_miller_rabin(n: int) -> bool:
    """
    Deterministischer Miller-Rabin Test für n < 2^64.
    Basen: 2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37
    """
    if n < 2: return False
    if n in (2, 3): return True
    if n % 2 == 0: return False
    
    # Zerlege n-1 = d * 2^r
    d = n - 1
    r = 0
    while d % 2 == 0:
        d //= 2
        r += 1
        
    # Zeugen für n < 2^64 (sinclair et al.)
    bases = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37]
    
    for a in bases:
        if a >= n: break
        
        # Berechne x = a^d mod n
        # pow(a, d, n) ist in Python extrem optimiert (Modular Exponentiation)
        x = pow(a, d, n)
        
        if x == 1 or x == n - 1:
            continue
            
        is_composite = True
        for _ in range(r - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                is_composite = False
                break
        
        if is_composite:
            return False
            
    return True

# ===================== BENCHMARK =====================

def benchmark():
    iterations = 5 # Trial Division ist LANGSAM, daher wenige Iterationen
    
    print(f"Benchmarking Primzahltest für n = {CANDIDATE_13} (10^13)...")
    
    # Trial Div
    t0 = time.perf_counter()
    for _ in range(iterations):
        assert is_prime_trial(CANDIDATE_13) == True
    dt_trial = (time.perf_counter() - t0) / iterations
    print(f"Trial Division avg: {dt_trial*1000:.4f} ms")
    
    # Miller Rabin
    # Hier können wir mehr Iterationen machen, weil es schneller sein sollte
    mr_iterations = 1000
    t0 = time.perf_counter()
    for _ in range(mr_iterations):
        assert is_prime_miller_rabin(CANDIDATE_13) == True
    dt_mr = (time.perf_counter() - t0) / mr_iterations
    print(f"Miller-Rabin avg: {dt_mr*1000:.4f} ms") # Mikrosekunden-Bereich?
    
    speedup = dt_trial / dt_mr
    print(f"SPEEDUP: {speedup:.1f}x")
    
    print("-" * 40)
    print(f"Benchmarking Primzahltest für n = {CANDIDATE_14} (10^14)...")
    
    # Trial Div
    t0 = time.perf_counter()
    for _ in range(iterations):
        is_prime_trial(CANDIDATE_14)
    dt_trial_14 = (time.perf_counter() - t0) / iterations
    print(f"Trial Division avg: {dt_trial_14*1000:.4f} ms")
    
    # Miller Rabin
    t0 = time.perf_counter()
    for _ in range(mr_iterations):
        is_prime_miller_rabin(CANDIDATE_14)
    dt_mr_14 = (time.perf_counter() - t0) / mr_iterations
    print(f"Miller-Rabin avg: {dt_mr_14*1000:.4f} ms")
    
    speedup_14 = dt_trial_14 / dt_mr_14
    print(f"SPEEDUP: {speedup_14:.1f}x")

if __name__ == "__main__":
    benchmark()
