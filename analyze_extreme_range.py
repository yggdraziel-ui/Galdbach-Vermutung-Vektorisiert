import pandas as pd
import numpy as np
import math
import matplotlib.pyplot as plt
import time

# ===================== CONFIG =====================
# Extremer Bereich bis 10^18 (Grenze für unsigned 64-bit int ist ~1.8 * 10^19)
# Wir testen, ob "Widerspenstigkeit" (benötigte Iterationen) mit n eskaliert.
SCAN_COUNTS = 2000  # Mehr Samples für bessere Statistik
MAGNITUDES = [10**14, 10**15, 10**16, 10**17, 10**18]

class GoldbachStatsExtreme:
    def __init__(self):
        # Wir heben das Limit an, falls wir extrem tiefe Täler finden
        # 2 Mio als Limit gibt uns Primzahlen bis Index ~148k
        self.primes = self._sieve(2_000_000) 
        
    def _sieve(self, limit):
        is_prime = np.ones(limit + 1, dtype=bool)
        is_prime[:2] = False
        is_prime[4::2] = False
        for i in range(3, int(math.isqrt(limit)) + 1, 2):
            if is_prime[i]: is_prime[i*i::2*i] = False
        return np.nonzero(is_prime)[0]

    def is_prime_mr(self, n: int) -> bool:
        """Deterministischer Miller-Rabin bis 2^64"""
        if n < 2: return False
        if n in (2, 3): return True
        if n % 2 == 0: return False
        
        # Fast fail composites
        if n % 3 == 0: return False
        if n % 5 == 0: return False
        
        d = n - 1
        r = 0
        while d % 2 == 0:
            d //= 2
            r += 1
            
        # Standard bases for 2^64
        for a in [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37]:
            if a >= n: break
            x = pow(int(a), int(d), int(n))
            if x == 1 or x == n - 1: continue
            for _ in range(r - 1):
                x = pow(x, 2, int(n))
                if x == n - 1: break
            else: return False
        return True

    def get_stats(self, n):
        """
        Returns: (index_of_p, p, time_us)
        """
        t0 = time.perf_counter()
        for idx, p in enumerate(self.primes):
            if p > n // 2: break
            
            # Goldbach Check
            # n - p
            q = n - p
            if self.is_prime_mr(q):
                dt = (time.perf_counter() - t0) * 1_000_000 # Microseconds
                return idx + 1, int(p), dt
        return -1, -1, 0

def run_extreme_analysis():
    stats = GoldbachStatsExtreme()
    results = []
    
    print(f"Starte Extreme Range Analysis ({SCAN_COUNTS} Samples pro Magnitude)...")
    print(f"{'Mag':<10} {'Avg Idx':<10} {'Max Idx':<10} {'Time(µs)':<10} {'Anomalous (>150)?'}")
    
    comparison_data = [] # Für Plot
    
    for mag in MAGNITUDES:
        # Generiere Zufallszahlen um diesen Bereich
        # Achtung: Python int ist arbitrary precision, kann also > 2^64
        # Aber Miller-Rabin Implementierung oben ist streng genommen nur bis 2^64 deterministisch validiert.
        # 10^18 < 2^64 (~1.84 * 10^19). Also sicher.
        
        idx_list = []
        time_list = []
        
        for _ in range(SCAN_COUNTS):
            import random
            val = random.randint(mag, mag + int(mag*0.5)) # Streuung
            if val % 2 != 0: val += 1
            
            idx, p, dt = stats.get_stats(val)
            idx_list.append(idx)
            time_list.append(dt)
            
            results.append({
                "mag": mag,
                "n": val,
                "iter": idx,
                "p": p,
                "time_us": dt
            })
            
        avg_idx = np.mean(idx_list)
        max_idx = np.max(idx_list)
        avg_time = np.mean(time_list)
        
        # Check for change compared to previous (we knew ~140 was max)
        is_anomalous = "YES" if max_idx > 150 else "No"
        
        print(f"10^{int(np.log10(mag)):<2}     {avg_idx:<10.1f} {max_idx:<10} {avg_time:<10.1f} {is_anomalous}")
        
        comparison_data.append({
            "mag": mag,
            "avg_iter": avg_idx,
            "max_iter": max_idx
        })

    df = pd.DataFrame(results)
    df.to_csv("extreme_stats.csv", index=False)
    
    # Plotting Evolution
    comp_df = pd.DataFrame(comparison_data)
    
    plt.figure(figsize=(10, 6))
    plt.plot(comp_df['mag'], comp_df['avg_iter'], 'b-o', label='Average Iterations required')
    plt.plot(comp_df['mag'], comp_df['max_iter'], 'r--s', label='Maximum Iterations observed')
    
    plt.xscale('log')
    plt.xlabel('Magnitude n')
    plt.ylabel('Iterations (Goldbach Index)')
    plt.title('Extreme Range Analysis: Does Stubbornness Scale?')
    plt.legend()
    plt.grid(True)
    plt.savefig('extreme_scale_analysis.png')
    
    # Histogramm für 10^18
    subset_18 = df[df['mag'] == 10**18]['iter']
    plt.figure()
    plt.hist(subset_18, bins=50, color='purple', alpha=0.7)
    plt.title('Distribution at 10^18')
    plt.xlabel('Iterations required')
    plt.ylabel('Count')
    plt.savefig('distribution_10_18.png')

    return df

if __name__ == "__main__":
    run_extreme_analysis()
