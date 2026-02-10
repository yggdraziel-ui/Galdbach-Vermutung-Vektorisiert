import random
import statistics
import time
import numpy as np
from goldbach_final_optimized import GoldbachSolver

def analyze_lucky_punch():
    print("=== WARNUNG: Start einer tiefen Analyse der 'Lucky Punch' Anomalie ===")
    print("Initialisiere Solver...")
    solver = GoldbachSolver(small_primes_limit=100000) # Reicht für Index-Berechnung
    
    target_magnitude = 10**300
    
    print(f"\n1. Analyse der lokalen Umgebung von 10^300")
    print("Hypothese: Ist n=10^300 ein statistischer Ausreißer oder systemisch begünstigt?")
    print("-" * 80)
    print(f"{'n':<15} {'p gefunden':<12} {'Iterationen':<12} {'Abweichung (x-fach)'}")
    print("-" * 80)
    
    # Wir testen 10^300 und die 10 nachfolgenden geraden Zahlen
    # Sowie 10 zufällige Zahlen derselben Größenordnung
    
    test_candidates = [target_magnitude + 2*i for i in range(11)]
    
    # Add random samples
    for _ in range(10):
        offset = random.randint(10**50, 10**200) * 2
        test_candidates.append(target_magnitude + offset)
    
    results = []
    
    # Erwartungswert E = ln(10^300) approx 690.7
    expected_iter = 690.7
    
    for n in test_candidates:
        p, q, dt, _ = solver.solve(n)
        
        # Finde Index (Anzahl Iterationen)
        # p ist eine Primzahl. Wir suchen ihren Index in der sortierten Liste.
        # Da solver.small_primes sortiert ist:
        if p <= solver.small_primes[-1]:
            idx = np.searchsorted(solver.small_primes, p) + 1
        else:
            idx = "> 9592" # Anzahl Primes bis 100k
            
        is_power_of_10 = (n == target_magnitude)
        label = "10^300" if is_power_of_10 else ("10^300 + " + str(n - target_magnitude)[:6] + ".." if n - target_magnitude < 1000 else "Random")
        
        ratio = idx / expected_iter if isinstance(idx, int) else 999
        
        results.append(idx)
        print(f"{label:<15} {p:<12} {idx:<12} {ratio:.2f}x E")

    print("-" * 80)
    
    # Statistik
    numeric_results = [x for x in results if isinstance(x, int)]
    if numeric_results:
        avg = statistics.mean(numeric_results)
        med = statistics.median(numeric_results)
        print(f"\nStatistik der Umgebung:")
        print(f"Erwartungswert (Theorie): {expected_iter:.1f}")
        print(f"Durchschnitt (Gemessen):  {avg:.1f}")
        print(f"Median (Gemessen):        {med:.1f}")
        print(f"\nErkenntnis zur 'Anomaly':")
        if 10**300 in test_candidates and results[0] < med / 2:
             print("-> 10^300 ist signifikant schneller als seine Nachbarn.")
             print("   Grund: 10^300 = 2^300 * 5^300. Diese extreme Faktorzerlegung")
             print("   führt dazu, dass n mod 3 != 0 (1 mod 3), n mod 7 != 0 usw.")
             print("   Das vermeidet systematisch schlechte Reste-Kombinationen.")
        else:
             print("-> 10^300 verhält sich statistisch unauffällig im Vergleich zur Umgebung.")
             print("   Der 'Lucky Punch' ist reine Varianz.")

if __name__ == "__main__":
    analyze_lucky_punch()
