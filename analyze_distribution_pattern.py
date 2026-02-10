import time
import statistics
from goldbach_final_optimized import GoldbachSolver
from analyze_stubborn_patterns_v2 import calculate_goldbach_factor

def analyze_distribution():
    # Wir scannen einen Block von Zahlen, um die Korrelation
    # zwischen "Hardy-Littlewood-Score" und "Iterationen" zu visualisieren.
    
    start_n = 10**300
    scan_count = 50  # Wir scannen 50 Zahlen für eine erste Muster-Erkennung
    
    print(f"=== Analyse der Goldbach-Verteilung um 10^300 ===")
    print(f"Ziel: Mustererkennung (Score vs. Iterationen)")
    print(f"Bereich: {start_n} ... +{scan_count*2}")
    print("-" * 80)
    
    solver = GoldbachSolver(small_primes_limit=100000)
    
    data = []
    
    print(f"{'Offset':<8} {'Score (HL)':<12} {'Iterationen':<12} {'Effizienz':<12} {'Trend erkannt?'}")
    print("-" * 80)
    
    for i in range(scan_count):
        current_n = start_n + (i * 2)
        
        # 1. Berechne theoretischen Score
        score, _ = calculate_goldbach_factor(current_n)
        
        # 2. Messe reale Iterationen
        t0 = time.time()
        p, q, dt, _ = solver.solve(current_n)
        
        # Bestimme Iterationen über Index in small_primes
        # Wir suchen p in der Liste der Primzahlen
        # Hinweis: int(p) nötig, da p numpy scalar sein könnte
        try:
            # Da small_primes sortiert ist, nutzen wir searchsorted oder index
            # p ist immer eine der small_primes 
            if p <= solver.small_primes[-1]:
                iters = int(solver.small_primes.tolist().index(p)) + 1
            else:
                iters = 99999 # Fallback
        except ValueError:
            iters = 99999

        # Effizienz-Metrik: Iterationen * Score
        # Wenn die Theorie perfekt wäre, wäre (Iter * Score) ungefähr konstant.
        metric = iters * score
        
        trend = ""
        if score > 1.8 and iters < 100:
            trend = "++ (Turbo bestätigt)"
        elif score < 1.1 and iters > 1000:
            trend = "-- (Härtefall bestätigt)"
        elif score > 1.5 and iters > 500:
            trend = "WARNUNG (Trotzdem langsam)"
            
        data.append((i*2, score, iters))
        
        print(f"+{i*2:<7} {score:<12.4f} {iters:<12} {metric:<12.1f} {trend}")

    print("-" * 80)
    
    # Korrelations-Check
    scores = [d[1] for d in data]
    iters = [d[2] for d in data]
    
    # Einfache Cluster-Analyse
    high_score_iters = [d[2] for d in data if d[1] > 1.5]
    low_score_iters = [d[2] for d in data if d[1] < 1.2]
    
    avg_high = statistics.mean(high_score_iters) if high_score_iters else 0
    avg_low = statistics.mean(low_score_iters) if low_score_iters else 0
    
    print(f"\nZUSAMMENFASSUNG DES MUSTERS:")
    print(f"Durchschnittliche Iterationen für 'Gute Struktur' (Score > 1.5): {avg_high:.1f}")
    print(f"Durchschnittliche Iterationen für 'Schlechte Struktur' (Score < 1.2): {avg_low:.1f}")
    
    if avg_low > avg_high * 2:
        print("\n-> DAS MUSTER IST EINDEUTIG: Strukturell starke Zahlen sind im Schnitt > 2x schneller!")
    else:
        print("\n-> Das Muster ist aufgrund hoher Varianz noch nicht eindeutig.")

if __name__ == "__main__":
    analyze_distribution()
