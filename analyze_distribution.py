import pandas as pd
import numpy as np
import math
import matplotlib.pyplot as plt

# ===================== CONFIG =====================
# Wir scannen eine Reihe von Größenordnungen und prüfen jeweils VIELE Zufallszahlen
# um zu sehen, wie oft "widerspenstige" Zahlen auftauchen.
# Ziel: Verteilung der "benötigten Iterationen" (Goldbach-Index) finden.

SCAN_COUNTS = 1000  # Pro Magnitude 1000 Zahlen testen
MAGNITUDES = [10**6, 10**9, 10**12, 10**14]

class GoldbachStats:
    def __init__(self):
        # Wir brauchen nur kleine Primes zum "Iterieren"
        self.primes = self._sieve(100_000) 
        
    def _sieve(self, limit):
        is_prime = np.ones(limit + 1, dtype=bool)
        is_prime[:2] = False
        is_prime[4::2] = False
        for i in range(3, int(math.isqrt(limit)) + 1, 2):
            if is_prime[i]: is_prime[i*i::2*i] = False
        return np.nonzero(is_prime)[0]

    def is_prime_mr(self, n: int) -> bool:
        """Deterministischer Miller-Rabin (optimized)"""
        if n < 2: return False
        if n in (2, 3): return True
        if n % 2 == 0: return False
        
        # Schnelltest gegen kleine Primes, die wir eh schon haben
        # Das beschleunigt den Test enorm bei Composite-Zahlen
        if n % 3 == 0: return False
        if n % 5 == 0: return False
        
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

    def get_goldbach_index(self, n):
        """
        Gibt zurück, die wievielte Primzahl zum Erfolg führte.
        (Index 1 = 3, Index 2 = 5, ...)
        Gibt auch p zurück.
        """
        for idx, p in enumerate(self.primes):
            if p > n // 2: break
            if self.is_prime_mr(n - p):
                return idx + 1, int(p)
        return -1, -1

# ===================== RUN ANALYSIS =====================
def run_analysis():
    stats = GoldbachStats()
    all_results = []
    
    print(f"Starte statistische Analyse ({SCAN_COUNTS} Samples pro Magnitude)...")
    
    for mag in MAGNITUDES:
        print(f"Scanne Bereich ~ {mag}...")
        
        # Erzeuge Zufallszahlen
        # Wir nehmen zufällige gerade Zahlen im Bereich [mag, mag + 2*SCAN_COUNTS]
        start = mag
        if start % 2 != 0: start += 1
        
        current_results = []
        for i in range(SCAN_COUNTS):
            # Wir nehmen zufällige Abstände, um nicht lokal korreliert zu sein
            offset = np.random.randint(0, mag, dtype=np.int64) if mag < 2**63 else 0 
            # Besser: Festes Fenster oder echtes Random? 
            # Echtes Random bei 10^14 ist besser.
            
            # Python random für big ints
            import random
            val = random.randint(mag, mag * 10)
            if val % 2 != 0: val += 1
            
            idx, p = stats.get_goldbach_index(val)
            current_results.append(idx)
            
            all_results.append({
                "magnitude": mag,
                "n": val,
                "required_checks": idx,
                "found_p": p
            })

        # Zwischenbericht
        avg_idx = np.mean(current_results)
        max_idx = np.max(current_results)
        print(f"  -> Avg Checks: {avg_idx:.1f}, Max Checks: {max_idx}")

    df = pd.DataFrame(all_results)
    df.to_csv("goldbach_statistics.csv", index=False)
    return df

if __name__ == "__main__":
    df = run_analysis()
    
    # === PLOTTING ===
    # 1. Histogramm der Iterationen (log scaled y)
    plt.figure(figsize=(10, 6))
    for mag in MAGNITUDES:
        subset = df[df['magnitude'] == mag]
        # Counts zählen
        counts = subset['required_checks'].value_counts().sort_index()
        plt.plot(counts.index, counts.values, 'o-', label=f"N ~ 10^{int(np.log10(mag))}", alpha=0.7)
    
    plt.yscale('log')
    plt.xlabel('Benötigte Checks (Index der Primzahl)')
    plt.ylabel('Häufigkeit (Anzahl Zahlen)')
    plt.title('Wie oft muss man "würfeln", bis Goldbach stimmt?')
    plt.legend()
    plt.grid(True, which="both", alpha=0.3)
    plt.savefig('goldbach_distribution.png')
    
    # 2. Scatter: Gibt es eine Korrelation zur Größe N?
    plt.figure(figsize=(10, 6))
    plt.scatter(df['n'], df['required_checks'], alpha=0.5, s=10)
    plt.xscale('log')
    plt.xlabel('Größe von N')
    plt.ylabel('Benötigte Checks (Iterationen)')
    plt.title('Korrelation: Größe vs. Iterationen')
    plt.grid(True)
    plt.savefig('goldbach_correlation.png')
    
    # 3. Die "schlimmsten" Zahlen identifizieren
    worst = df.nlargest(10, 'required_checks')
    print("\nTOP 10 'WIDERSPENSTIGE' ZAHLEN (höchste Iterationszahl):")
    print(worst[['n', 'required_checks', 'found_p']])
