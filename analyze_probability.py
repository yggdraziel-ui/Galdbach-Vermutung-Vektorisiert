import time
import math
import pandas as pd
import random
import numpy as np
from goldbach_final_optimized import GoldbachSolver

def generate_primorials(limit_n=1e25):
    """Generiert Primoriale (Produkte der ersten k Primzahlen)."""
    primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97, 101, 103]
    primorials = []
    current = 1
    for p in primes:
        current *= p
        if current > limit_n:
            break
        if current > 4 and current % 2 == 0:
            primorials.append(current)
    return primorials

def get_expected_trials(n, actual_depth):
    """
    Berechnet die Wahrscheinlichkeit, dass man zufällig so tief suchen muss.
    Basierend auf dem Primzahlsatz: Wahrscheinlichkeit dass x Prim ist ~ 1/ln(x).
    """
    if n <= 2: return 0, 1.0
    
    # Wahrscheinlichkeit, dass eine zufällige Zahl bei n-p Prim ist
    # Wir nehmen näherungsweise an, n-p ist ungefähr n.
    prob_prime = 1 / math.log(n)
    
    # Wahrscheinlichkeit zu scheitern (Composite)
    prob_fail = 1 - prob_prime
    
    # Wahrscheinlichkeit, actual_depth mal hintereinander zu scheitern
    prob_sequence_fail = pow(prob_fail, actual_depth)
    
    # Erwartungswert für Versuche (Geometrische Verteilung)
    expected_trials = 1 / prob_prime
    
    return expected_trials, prob_sequence_fail

def run_comparative_analysis():
    solver = GoldbachSolver()
    
    # 1. Hole Primoriale (Die strukturierten Gegner)
    targets_primorial = generate_primorials(1e20) # Begrenzt für Lesbarkeit
    
    # 2. Hole Zufallszahlen gleicher Größenordnung (Die statistischen Gegner)
    targets_random = []
    for p in targets_primorial:
        # Erzeuge eine Zufallszahl in ähnlicher Größenordnung (+/- 50%)
        # Muss gerade sein
        magnitude = int(p)
        if magnitude < 10: continue
        rand_n = random.randint(int(magnitude * 0.8), int(magnitude * 1.2))
        if rand_n % 2 != 0: rand_n += 1
        targets_random.append(rand_n)
        
    results = []
    
    print("\n--- Start Comparative Analysis: Structure vs. Variance ---\n")
    
    # Wrapper helper
    def process(n, type_label):
        attempts = 0 # Fallback
        try:
            p, q, dt, method = solver.solve(n)
            # Berechne Iterationen anhand des gefundenen p
            # p muss in small_primes sein
            idx = np.searchsorted(solver.small_primes, p)
            if idx < len(solver.small_primes) and solver.small_primes[idx] == p:
                iterations = idx + 1
            else:
                iterations = -1 # Should not happen if p found
            
            exp_trials, prob_bad_luck = get_expected_trials(n, iterations)
            
            results.append({
                "type": type_label,
                "n_val": n,
                "n": f"{n:.1e}",
                "depth": iterations,
                "exp_depth": f"{exp_trials:.1f}",
                "p_val": f"{prob_bad_luck:.4f}", 
                "time": f"{dt:.2f}ms"
            })
        except Exception as e:
            print(f"Error processing {n}: {e}")

    # Teste Primoriale
    for n in targets_primorial:
        process(n, "Structure (Primorial)")

    # Teste Zufall
    for n in targets_random:
        process(n, "Variance (Random)   ")
        
    df = pd.DataFrame(results)
    # Sortieren für schönen Vergleich (nach n Value)
    df = df.sort_values(by=["n_val", "type"])
    
    # Droppe n_val für Anzeige
    display_cols = ["type", "n", "depth", "exp_depth", "p_val", "time"]
    print(df[display_cols].to_string(index=False))
    
    print("\n\nLegende:")
    print("depth:      Tatsächliche Anzahl der Prüfungen bis Treffer.")
    print("exp_depth:  Theoretisch erwartete Anzahl (1/Dichte).")
    print("p_val:      Wahrscheinlichkeit, dass depth durch reinen Zufall erreicht wird.")
    print("            (Hohe Zahl = Normales Verhalten, Sehr kleine Zahl = Statistisches Pech oder Struktur)")
    print("            Bei p_val < 0.05 reden wir von Signifikanz (strukturelle Härte).")

if __name__ == "__main__":
    run_comparative_analysis()
