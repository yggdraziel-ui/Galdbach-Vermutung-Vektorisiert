import time
import math
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ===================== Helpers =====================

def is_prime(n: int) -> bool:
    """Standard scalar primality test."""
    if n < 2: return False
    if n == 2: return True
    if n % 2 == 0: return False
    root = int(math.isqrt(n))
    for d in range(3, root + 1, 2):
        if n % d == 0:
            return False
    return True

def get_primes_up_to(limit):
    """Sieve of Eratosthenes using NumPy."""
    sieve = np.ones(limit + 1, dtype=bool)
    sieve[:2] = False
    sieve[4::2] = False
    for i in range(3, int(math.isqrt(limit)) + 1, 2):
        if sieve[i]:
            sieve[i*i::2*i] = False
    return np.nonzero(sieve)[0]

# Pre-compute small primes candidates to use in linear scan
MAX_PRIME_CANDIDATE = 1_000_000
SMALL_PRIMES = get_primes_up_to(MAX_PRIME_CANDIDATE)

# ===================== Methods =====================

def method_linear_python(n: int):
    """
    Standard iterative checks: 3, 5, 7, ...
    Stops immediately upon finding the first pair.
    """
    t0 = time.perf_counter()
    count = 0
    found = None
    
    # Iterate through our pre-computed primes to keep it fair (vs generating them)
    # or iterate odd numbers. Iterating primes is 'Linear Strategy'.
    for p in SMALL_PRIMES:
        if p > n // 2:
            break
        count += 1
        q = n - p
        if is_prime(q):
            found = (p, q)
            break
            
    dt = time.perf_counter() - t0
    return dt * 1e6, count, found  # return microseconds

def method_linear_vectorized(n: int, batch_size=1000):
    """
    Vectorized linear scan. 
    Processes 'batch_size' primes at a time.
    Calculates Q = n - P_batch.
    Checks primality of Q_batch in parallel (conceptually).
    """
    t0 = time.perf_counter()
    count_checks = 0
    found = None
    
    limit = n // 2
    
    # 1. Slice useful primes
    # Doing binary search to find end index would be optimal, 
    # but let's just assume we iterate until we find it or exceed.
    
    idx = 0
    total_primes = len(SMALL_PRIMES)
    
    while idx < total_primes:
        # Get Batch
        end_idx = min(idx + batch_size, total_primes)
        p_batch = SMALL_PRIMES[idx:end_idx]
        
        # Check boundary
        if p_batch[0] > limit:
            break
            
        # Optional: trim batch if it exceeds n/2 inside
        if p_batch[-1] > limit:
            p_batch = p_batch[p_batch <= limit]
            
        # Vectorized calculation of q
        q_batch = n - p_batch
        
        # Vectorized Primality Test
        # Since q can be large (~10^8), we can't look up in a sieve easily (unless we have huge sieve).
        # We must run primality test on array.
        # Efficient approach in NumPy for array of large ints:
        # 1. Trial division by small primes (broadcasting)
        # 2. Map 'is_prime' to remaining.
        
        # Let's use a naive map first as baseline vectorization
        # (Note: np.vectorize is essentially a loop mostly, but manages types)
        # To be purely "vectorized arithmetic", we'd need to mod against many divisors.
        
        # Using a python list comprehension is often faster than np.vectorize for scalar functions
        # But let's verify if `vectorize` gives us 'code elegance' vs performance.
        # Actually proper vectorization:
        # q_batch % divisors != 0
        
        # Quick filter against very small primes to discard non-primes rapidly in vector mode
        # This is a "Vectorized Sieve-ish" check on the candidates
        filters = [3, 5, 7, 11, 13, 17, 19, 23]
        mask = np.ones(len(q_batch), dtype=bool)
        for f in filters:
            # q_batch % f != 0  (except if q_batch equals f, but q is large here)
            mask &= (q_batch % f != 0)
            
        # Candidates that passed small factor check
        candidates_indices = np.nonzero(mask)[0]
        
        # Check these thoroughly
        for local_idx in candidates_indices:
            q_val = q_batch[local_idx]
            count_checks += 1
            if is_prime(int(q_val)): # Scalar fallback for the "Hard" check
                found = (p_batch[local_idx], q_val)
                break
        
        if found:
            break
            
        idx += batch_size
        
        # Add the "overhead" of the batch size to the logic count? 
        # The user cares about "Efficiency". We processed the whole batch logic.
        
    dt = time.perf_counter() - t0
    return dt * 1e6, count_checks, found

# ===================== Benchmark Runner =====================

def run_comparison():
    # Test values: Large even numbers
    test_values = [
        100_000_000, 
        100_000_002,
        # A number known to have small factors for n-p usually?
        250_000_000,
        500_000_000
    ]
    
    results = []
    
    print(f"Benchmarking Linear Approaches (Python vs Vectorized-Batch)...")
    print(f"Pre-computed small primes: {len(SMALL_PRIMES)}")
    
    for n in test_values:
        print(f"\nScanning n={n}...")
        
        # 1. Python Iterative
        t_py, c_py, pair_py = method_linear_python(n)
        print(f"  [Python] Time: {t_py:.1f} us, Pair: {pair_py}, Checks: {c_py}")
        
        # 2. Numpy Vectorized (Batch 1000)
        t_vec, c_vec, pair_vec = method_linear_vectorized(n, batch_size=1000)
        print(f"  [NumPy]  Time: {t_vec:.1f} us, Pair: {pair_vec}, Checks: {c_vec} (Hard checks)")
        
        results.append({
            "n": n,
            "py_time": t_py,
            "py_checks": c_py,
            "vec_time": t_vec,
            "vec_checks": c_vec
        })
        
    return pd.DataFrame(results)

if __name__ == "__main__":
    df = run_comparison()
    print("\n=== Summary (Times in microseconds) ===")
    print(df)
    
    # Save chart
    if not df.empty:
        df.plot(x="n", y=["py_time", "vec_time"], kind="bar", logy=True)
        plt.title("Runtime: Linear Python vs. NumPy Vectorized (Log Scale)")
        plt.ylabel("Microseconds")
        plt.tight_layout()
        plt.savefig("bench_linear_vec_comparison.png")
        print("Plot saved to bench_linear_vec_comparison.png")

