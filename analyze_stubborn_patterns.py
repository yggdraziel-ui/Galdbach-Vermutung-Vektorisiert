import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import math
from goldbach_final_optimized import GoldbachSolver

# ===================== CONFIG =====================
# Wir untersuchen Zahlen, die eine hohe "Goldbach-Tiefe" haben (kleinstes p ist groß).
# Hypothese: Zahlen, die durch viele kleine Primzahlen teilbar sind (primorial-ähnlich),
# eliminieren viele potenzielle q = n - p Kandidaten, weil n mod k = 0 und p mod k != 0
# --> q mod k != 0. 
# Warte... wenn n durch 3 teilbar ist, und wir testen p=3, dann ist q teilbar durch 3 -> nicht prim.
# Wenn n NICHT durch 3 teilbar ist (z.B. Rest 1), und wir testen p=7 (Rest 1), dann q = 1-1 = 0 mod 3 -> teilbar.
#
# Wir generieren "Primorials" (Produkte kleiner Primzahlen) und testen deren Verhalten.

class PatternAnalyzer(GoldbachSolver):
    def get_iteration_depth(self, n):
        limit = n // 2
        
        # Manuelle Iteration, um Zähler zu haben
        count = 0
        for i, p in enumerate(self.small_primes):
            count += 1
            if p > limit: break
            
            p_val = int(p)
            q_val = n - p_val
            
            # Smart check logic inline
            is_composite = False
            if q_val % 3 == 0 and q_val > 3: is_composite = True
            elif q_val % 5 == 0 and q_val > 5: is_composite = True
            elif q_val % 7 == 0 and q_val > 7: is_composite = True
            
            if not is_composite:
                if self.is_prime_scalar(q_val):
                    return i + 1, p_val, count # Found
        return -1, -1, count

def run_pattern_search():
    analyzer = PatternAnalyzer(small_primes_limit=100_000)
    
    # 1. Teste Potenzen von 10 (haben wir schon)
    # 2. Teste "Smooth Numbers" (Produkte kleiner Primzahlen) -> Primorials
    # Primorial P_k = Produkt der ersten k Primzahlen.
    # WICHTIG: Goldbach gilt nur für GERADE Zahlen.
    # P_k ist immer durch 2 teilbar.
    
    primes = analyzer.small_primes[:30] # ersten 30 Primzahlen
    primorials = []
    curr = 1
    results = []
    
    print(f"{'Type':<15} {'Value (approx)':<20} {'Iteration Depth':<15} {'Found p':<10}")
    
    # Primorials testen
    curr = 1
    for p in primes:
        curr *= int(p)
        if curr < 6: continue # Muss > 2 und gerade sein
        if curr > 10**25: break 
        
        # Teste n = Primorial
        idx, found_p, count = analyzer.get_iteration_depth(curr)
        results.append({"type": "Primorial", "n": curr, "depth": idx, "p": found_p})
        print(f"{'Primorial':<15} {f'{curr:.2e}':<20} {idx:<15} {found_p:<10}")
        
    # Produkte von Primzahlen verschieben?
    # n = Primorial
    # n habt Teiler 2, 3, 5, 7, 11...
    # Wenn wir p=13 testen -> q = n - 13.
    # q ist nicht durch 2,3,5,7,11 teilbar (weil n es ist, aber 13 nicht).
    # q ist durch 13 teilbar (weil n es ist, und 13 es ist). -> q composite!
    # Das heißt: Wenn n durch p teilbar ist, ist n-p auch durch p teilbar -> composite.
    # => Primorials "töten" alle p, die in ihrem Produkt enthalten sind!
    # => Bei n = 2*3*5*7...*47 muss p eine Primzahl sein, die NICHT in n enthalten ist (also p > 47).
    # Das erzwingt eine hohe Tiefe!
    
    print("\n--- Analyse ---")
    df = pd.DataFrame(results)
    if not df.empty:
        print(df)
        
    return df

if __name__ == "__main__":
    run_pattern_search()
