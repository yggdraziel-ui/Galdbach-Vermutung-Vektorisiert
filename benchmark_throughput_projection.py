import time
from goldbach_final_optimized import GoldbachSolver

def throughput_test():
    # Settings
    start_n = 10**300 + 2
    duration_seconds = 30 # 30 Sekunden reichen für eine stabile Statistik
    
    print(f"=== Goldbach Throughput Benchmark (Prognose für 1h) ===")
    print(f"Startpunkt: 10^300 + 2 (Der 'Turbo'-Kandidat)")
    print(f"Testdauer:  {duration_seconds} Sekunden (Live-Messung)")
    print("-" * 60)
    
    print("Initialisiere Solver...")
    solver = GoldbachSolver(small_primes_limit=100000)
    
    count = 0
    start_time = time.time()
    current_n = start_n
    
    times = []
    
    try:
        while time.time() - start_time < duration_seconds:
            t0 = time.time()
            solver.solve(current_n)
            dt = time.time() - t0
            times.append(dt)
            
            count += 1
            current_n += 2
            
            # Kleiner Progress alle 10 
            if count % 5 == 0:
                elapsed = time.time() - start_time
                print(f"Status: {count} Zahlen geprüft ({elapsed:.1f}s)...", end="\r")
                
    except KeyboardInterrupt:
        pass
        
    total_time = time.time() - start_time
    
    print(f"\n\nFertig: {count} Prüfungen in {total_time:.2f}s")
    print("-" * 60)
    
    # Analysis
    avg_time = total_time / count if count > 0 else 0
    min_time = min(times) if times else 0
    max_time = max(times) if times else 0
    
    # Projection for 1 hour (3600 seconds)
    one_hour_count = (3600 / total_time) * count
    distance_reached = one_hour_count * 2 
    
    print(f"DURCHSATZ-PROGNOSE (1 STUNDE):")
    print(f"Anzahl geprüfter Zahlen:  ~ {int(one_hour_count):,}")
    print(f"Erreichter Offset ca.:    + {int(distance_reached):,}")
    print(f"Endpunkt nach 1h:         10^300 + {int(distance_reached)}")
    print("-" * 60)
    
    print(f"LAUFZEIT-ANALYSE:")
    print(f"Bester Fall (Turbo):      {min_time*1000:.2f} ms")
    print(f"Schlechtester Fall:       {max_time*1000:.2f} ms")
    print(f"Durchschnitt:             {avg_time*1000:.2f} ms")
    print("-" * 60)
    
    # Comparison to Baseline
    print(f"BENCHMARK vs. 'BEST CASE':")
    # Wir nehmen den gemessenen Bestwert dieses Laufs als Referenz für "Ideal"
    print(f"Wenn jede Zahl so perfekt strukturiert wäre wie der schnellste Kandidat:")
    theoretical_max = 3600 / min_time if min_time > 0 else 0
    print(f"-> Theoretisches Max (1h): {int(theoretical_max):,} Zahlen")
    
    efficiency = (one_hour_count / theoretical_max) * 100 if theoretical_max > 0 else 0
    loss_factor = avg_time / min_time if min_time > 0 else 1
    
    print(f"-> Realer Durchsatz:       {efficiency:.1f}% des theoretischen Maximums")
    print(f"-> Struktur-Verlust:       Faktor {loss_factor:.2f}x (durch ungünstige Primzahl-Reste bei Nachbarn)")

if __name__ == "__main__":
    throughput_test()
