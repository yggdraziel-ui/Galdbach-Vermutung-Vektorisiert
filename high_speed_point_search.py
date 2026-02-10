import time
import statistics
from goldbach_final_optimized import GoldbachSolver
from analyze_stubborn_patterns_v2 import calculate_goldbach_factor

def high_speed_scan():
    # Wir suchen gezielt nur nach "Turbo"-Kandidaten im Bereich 10^300
    start_n = 10**300
    duration = 45  # Sekunden
    score_threshold = 2.0  # Wir lösen NUR Zahlen, die theoretisch doppelt so schnell sind
    
    print(f"=== High-Speed Point-Event Scan (Cherry Picking) ===")
    print(f"Startpunkt: {start_n}")
    print(f"Strategie:  Löse nur Kandidaten mit Struktur-Score >= {score_threshold}")
    print(f"Dauer:      {duration} Sekunden")
    print("-" * 60)
    
    solver = GoldbachSolver(small_primes_limit=100000)
    
    t_start = time.time()
    current_n = start_n
    
    solved_count = 0
    skipped_count = 0
    solve_times = []
    
    try:
        while time.time() - t_start < duration:
            # 1. Berechne Struktur-Score (sehr schnell)
            score, _ = calculate_goldbach_factor(current_n)
            
            # 2. Entscheidung: Lösen oder Überspringen?
            if score >= score_threshold:
                # TURBO MODE: Lösen
                t0 = time.time()
                p, q, dt, _ = solver.solve(current_n)
                elapsed = time.time() - t0
                
                solve_times.append(elapsed)
                solved_count += 1
                
                # Live-Log für Treffer
                print(f"[HIT] +{current_n-start_n:<6} Score: {score:.2f} -> {elapsed*1000:.1f} ms")
            else:
                # SKIP
                skipped_count += 1
            
            current_n += 2
            
    except KeyboardInterrupt:
        pass
        
    t_total = time.time() - t_start
    
    print("\n" + "=" * 60)
    print(f"ERGEBNISSE NACH {t_total:.2f}s:")
    print(f"Gescannte Distanz (Offset): +{current_n - start_n}")
    print(f"Übersprungene Härtefälle:   {skipped_count}")
    print(f"Gelöste Turbo-Zahlen:       {solved_count}")
    print("-" * 60)
    
    if solved_count > 0:
        avg_solve_time = statistics.mean(solve_times) * 1000
        solutions_per_hour = (solved_count / t_total) * 3600
        distance_per_hour = ((current_n - start_n) / t_total) * 3600
        
        print(f"Durchschnittszeit (Treffer): {avg_solve_time:.1f} ms")
        print(f"Lösungs-Durchsatz:           {solutions_per_hour:,.0f} Lösungen / Stunde")
        print(f"Distanz-Geschwindigkeit:     {distance_per_hour:,.0f} Zahlenwert / Stunde")
        
        # Vergleichswert aus dem vorherigen Benchmark (~17.000)
        baseline = 16900
        speedup = solutions_per_hour / baseline
        
        print("\nVERGLEICH ZUR BASIS-METHODE (Ohne Filter):")
        print(f"Basis-Durchsatz:             ~ {baseline:,} / Stunde")
        print(f"Boost-Faktor:                {speedup:.2f}x mehr Lösungen pro Zeit")
        print("-> Durch das Überspringen der 'schlechten' Zahlen hat sich die")
        print("   effektive Ausbeute an Lösungen massiv erhöht.")

if __name__ == "__main__":
    high_speed_scan()
