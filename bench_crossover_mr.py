import time
import math
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ===================== CONFIG =====================
CHECK_RANGE = [10**9, 10**11, 10**13]
SMALL_PRIMES_LIMIT = 1_000_000

# ===================== PRIMALITY TEST (Miller-Rabin) =====================
def is_prime_mr(n: int) -> bool:
    """Deterministischer Miller-Rabin."""
    n = int(n)
    if n < 2: return False
    if n in (2, 3): return True
    if n % 2 == 0: return False
    
    d = n - 1
    r = 0
    while d % 2 == 0:
        d //= 2
        r += 1
        
    for a in [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37]:
        if a >= n: break
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(r - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True

# ===================== SETUP =====================
def get_primes_np(limit):
    sieve = np.ones(limit + 1, dtype=bool)
    sieve[:2] = False
    sieve[4::2] = False
    for i in range(3, int(math.isqrt(limit)) + 1, 2):
        if sieve[i]:
            sieve[i*i::2*i] = False
    return np.nonzero(sieve)[0]

SMALL_PRIMES = get_primes_np(SMALL_PRIMES_LIMIT)
MOD_FILTERS = np.array([3, 5, 7, 11, 13, 17, 19, 23, 29, 31], dtype=np.int64)

# ===================== STRATEGIES =====================

def strategy_python_mr(n):
    t0 = time.perf_counter()
    limit = n // 2
    for p in SMALL_PRIMES:
        if p > limit: break
        if is_prime_mr(n - p):
            return time.perf_counter() - t0
    return time.perf_counter() - t0

def strategy_vector_mr(n, batch_size=2048):
    t0 = time.perf_counter()
    limit = n // 2
    idx = 0
    total = len(SMALL_PRIMES)
    
    while idx < total:
        end = min(idx + batch_size, total)
        p_batch = SMALL_PRIMES[idx:end]
        if p_batch[0] > limit: break
        
        q_batch = n - p_batch
        
        # Filter
        remainders = q_batch[:, np.newaxis] % MOD_FILTERS
        mask = np.all(remainders != 0, axis=1)
        candidates = np.nonzero(mask)[0]
        
        for i in candidates:
            # Hier auch is_prime_mr nutzen!
            if is_prime_mr(int(q_batch[i])):
                return time.perf_counter() - t0
        idx += batch_size
        
    return time.perf_counter() - t0

# ===================== BENCHMARK =====================
def run_benchmark():
    results = []
    print(f"{'n':<12} {'Py+MR (ms)':<12} {'Vec+MR (ms)':<12} {'Winner'}")
    
    for n in CHECK_RANGE:
        # Use even numbers
        n = int(n)
        if n % 2 != 0: n += 1
        
        # Average over runs
        runs = 20 if n < 10**7 else 5
        py_times = []
        vec_times = []
        
        for _ in range(runs):
            # Variieren um Caching zu vermeiden
            curr_n = n 
            
            t_py = strategy_python_mr(curr_n) * 1000
            t_vec = strategy_vector_mr(curr_n) * 1000
            
            py_times.append(t_py)
            vec_times.append(t_vec)
            
        avg_py = np.median(py_times)
        avg_vec = np.median(vec_times)
        winner = "Python" if avg_py < avg_vec else "Vector"
        
        print(f"{n:<12} {avg_py:<12.4f} {avg_vec:<12.4f} {winner}")
        results.append({"n": n, "py": avg_py, "vec": avg_vec})
        
    return pd.DataFrame(results)

if __name__ == "__main__":
    df = run_benchmark()
    df.to_csv("crossover_data.csv", index=False)
    
    # Plot
    plt.figure(figsize=(10, 6))
    plt.plot(df['n'], df['py'], 'o-', label='Python + Miller Rabin')
    plt.plot(df['n'], df['vec'], 's-', label='Vector + Miller Rabin')
    plt.xscale('log')
    plt.yscale('log')
    plt.title('Crossover Search: Miller-Rabin Era')
    plt.ylabel('Time (ms)')
    plt.legend()
    plt.grid(True, which="both", alpha=0.3)
    plt.savefig('bench_crossover_mr.png')
