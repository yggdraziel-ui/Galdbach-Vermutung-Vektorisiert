import time
import math
import sys
from goldbach_final_optimized import GoldbachSolver

# Erweitere den Solver für extreme Größen
class GoldbachSolverExtreme(GoldbachSolver):
    def is_prime_scalar(self, n):
        # Original MR implementation in goldbach_final_optimized.py is optimized for < 2^64
        # Wir müssen sicherstellen, dass wir für n >= 2^64 sicher bleiben.
        n = int(n)
        if n < 2: return False
        
        # Determine deterministic vs probabilistic
        # 18446744073709551616 is 2^64
        limit_2_64 = 18446744073709551616
        
        if n < limit_2_64:
             return super().is_prime_scalar(n)
        else:
             # Probabilistic MR for huge numbers
             # Verwende Basis 2..37 plus Zufallsbasen für hohe Sicherheit
             import random
             if n % 2 == 0: return False
             
             d = n - 1
             r = 0
             while d % 2 == 0:
                 d //= 2
                 r += 1
                 
             # Statische Basen (gut für lower range) + Zufallsbasen
             # Für kryptographische Sicherheit bei 10^100 empfehlen sich ca 40 Runden random.
             bases = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37]
             for _ in range(20): # Additional random bases
                 bases.append(random.randint(38, n - 2))
             
             for a in bases:
                 x = pow(a, d, n)
                 if x == 1 or x == n - 1: continue
                 for _ in range(r - 1):
                     x = pow(x, 2, n)
                     if x == n - 1: break
                 else: return False
             return True

def run_limit_test():
    solver = GoldbachSolverExtreme()
    
    # Magnitudes to test
    # 2^64 approx 1.84 * 10^19
    magnitudes = [
        10**18,       # Safe Limit
        10**19,       # Border 2^64
        10**20,       # Huge
        10**30,       # Massive
        10**50,       # Crypto-light
        10**100,      # Googol (Crypto-standard)
        10**300,      # Huge Crypto key size (1024 bit approx)
        10**1000      # Absurd
    ]
    
    print("-" * 90)
    print(f"{'Magnitude':<10} {'n (approx)':<15} {'Status':<10} {'p':<8} {'Time (ms)':<10} {'Checks'}")
    print("-" * 90)
    
    for mag in magnitudes:
        # Erstelle gerade Zahl
        n = mag
        
        try:
            # Wir messen Zeit incl. random generation für n (wenn wir n randomisieren würden)
            # Hier fix n=10^x
            
            # Da unsere `solve` Funktion "found p" zurückgibt, sehen wir, wie schnell er p findet.
            # Da p meist klein ist, hängt die Zeit nur von der Dauer von `is_prime_scalar(huge_q)` ab.
            
            t0 = time.perf_counter()
            p, q, dt_internal, strat = solver.solve(n)
            t_total = (time.perf_counter() - t0) * 1000
            
            # Verifikation (Summe)
            check_sum = p + q == n
            
            print(f"10^{int(math.log10(mag)):<3}    {str(n)[:10]}...    {'OK' if check_sum else 'FAIL':<10} {p:<8} {t_total:<10.3f} (Strat: {strat})")
            
        except Exception as e:
            print(f"10^{int(math.log10(mag))}  ERROR: {e}")

if __name__ == "__main__":
    run_limit_test()
