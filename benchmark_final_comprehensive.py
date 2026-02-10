import time
import random
import pandas as pd
from goldbach_final_optimized import GoldbachSolver
from limit_stress_test import GoldbachSolverExtreme

def generate_huge_primorial(target_magnitude):
    """Generates a primorial number close to the target magnitude."""
    primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97, 101]
    res = 1
    for p in primes:
        if res * p > target_magnitude:
            break
        res *= p
    # Now just multiply by small primes to reach magnitude without adding new prime factors (keeping it 'smooth')
    # limiting factors to 2,3,5 to maintain "stubbornness" against small p checks? 
    # Actually, primorials are defined by p_k#. 
    # To get to 10^100 with primorial structure is hard (needs huge primes).
    # Instead, we simulate a number with NO small prime factors for q (n has small prime factors).
    # If n is primorial, n is divisible by 2,3,5,7...
    # Then q = n - p. If p=3, n is div by 3, so q div by 3. -> q composite.
    # So constructing a large primorial is the consistent way to force deep searches.
    
    # Approx Primorials:
    # 10^18 is approx product of primes up to 53.
    # 10^100 is impossible to compute exactly as primorial in short time/code without big list.
    # We will use the standard magnitudes for stress test.
    return None

def run_stress_test():
    solver = GoldbachSolverExtreme()
    
    test_cases = [
        ("Standard High", 10**18),
        ("Limit Int64",   9 * 10**18), # Just before numpy break
        ("Python Entry",  2 * 10**19), # Just into Python mode
        ("Huge 10^50",    10**50),
        ("Huge 10^100",   10**100),
        ("Huge 10^300",   10**300),
        ("Monster 10^1000", 10**1000)
    ]
    
    print(f"{'Name':<20} | {'n (approx)':<15} | {'Val':<8} | {'p':<8} | {'Time (ms)':<10} | {'Method'}")
    print("-" * 100)
    
    results = []
    
    for name, n in test_cases:
        # Ensure even
        if n % 2 != 0: n += 1
        
        start_time = time.perf_counter()
        try:
            # We use verify_goldbach if available, else solve
            # limit_stress_test used solve() indirectly or manually? 
            # optimized solver has 'solve'.
            p, q, dt_internal, method = solver.solve(n)
            
            total_dt = (time.perf_counter() - start_time) * 1000
            
            # Safe display for n > 10^308
            n_disp = f"{str(n)[0]}.{str(n)[1]}e+{len(str(n))-1}"
            
            print(f"{name:<20} | {n_disp:<15} | {'OK' if p else 'FAIL':<8} | {str(p):<8} | {total_dt:<10.2f} | {method}")
            results.append({
                "Name": name,
                "n": n,
                "Time_ms": total_dt,
                "Method": method
            })
        except Exception as e:
            n_disp = f"{str(n)[0]}.{str(n)[1]}e+{len(str(n))-1}"
            print(f"{name:<20} | {n_disp:<15} | ERROR    | -        | -          | {e}")

    # Additional: 5 Random samples at 10^100 to check 'Bad Luck' variance smoothing
    print("\n--- Variance Check at 10^100 (5 Samples) ---")
    variance_times = []
    for i in range(5):
        n = 10**100 + random.randint(2, 10**98)
        if n % 2 != 0: n += 1
        
        t0 = time.perf_counter()
        p, q, dt, meth = solver.solve(n)
        tot = (time.perf_counter() - t0) * 1000
        variance_times.append(tot)
        print(f"Sample {i+1}: p={p}, Time={tot:.2f}ms")
        
    avg = sum(variance_times) / len(variance_times)
    print(f"Average Time @ 10^100: {avg:.2f}ms")

if __name__ == "__main__":
    run_stress_test()
