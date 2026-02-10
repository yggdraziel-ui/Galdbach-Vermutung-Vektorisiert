import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from goldbach_final_optimized import GoldbachSolver
import time

# =============================================================================
# FINALE EVALUATION: HYBRID SMART-CHECK (Miller-Rabin + Modulo Filter)
# =============================================================================

def run_final_evaluation():
    solver = GoldbachSolver(small_primes_limit=2_000_000)
    
    # Test-Datensatz: 
    # Mix aus Standard-Zahlen (10^x) und bekannten "widerspenstigen" Zahlen (aus analyze_distribution.py)
    # um die Robustheit zu beweisen.
    test_candidates = [
        ("10^6", 10**6),
        ("10^9", 10**9),
        ("10^12", 10**12),
        ("10^13", 10**13),
        ("10^14", 10**14),
        # Zufällige große Zahlen
        ("Rand 10^12", 10**12 + 123456),
        ("Stubborn (Max Iter)", 864127694915278) # Aus unserer Analyse (benötigte 140 Checks)
    ]
    
    results = []
    
    print("\n" + "="*80)
    print(f"{'Label':<15} {'n':<18} {'p':<8} {'q':<18} {'Time (ms)':<10} {'Method'}")
    print("="*80)
    
    for label, n in test_candidates:
        if n % 2 != 0: n += 1 # Ensure even
        
        # Mehrfache Messung für Präzision
        durations = []
        result_row = None
        
        for _ in range(10):
            p, q, dt, method = solver.solve(n)
            durations.append(dt)
            if result_row is None:
                result_row = (p, q, method)
        
        avg_dt = sum(durations) / len(durations)
        p, q, method = result_row
        
        print(f"{label:<15} {n:<18} {p:<8} {q:<18} {avg_dt:<10.4f} {method}")
        
        results.append({
            "Label": label,
            "n": n,
            "Time_ms": avg_dt,
            "p": p,
            "Method": method
        })
        
    return pd.DataFrame(results)

if __name__ == "__main__":
    df = run_final_evaluation()
    
    # Plotting
    plt.figure(figsize=(10, 6))
    
    # Wir filtern nur die 10^x Werte für die Skalierungs-Linie
    df_scale = df[df['Label'].str.startswith('10^')]
    
    plt.plot(df_scale['n'], df_scale['Time_ms'], 'o-', color='blue', label='Hybrid Smart-Check Performance', linewidth=2, markersize=8)
    
    # Add stubborn point
    stubborn = df[df['Label'].str.contains('Stubborn')]
    if not stubborn.empty:
        plt.scatter(stubborn['n'], stubborn['Time_ms'], color='red', s=100, label='Worst Case (Stubborn Number)', zorder=5)
    
    plt.xscale('log')
    plt.ylabel('Time (ms)')
    plt.xlabel('Magnitude n')
    plt.title('Finale Auswertung: Goldbach Performance (CPU Optimized)')
    plt.grid(True, which="both", alpha=0.3)
    plt.legend()
    
    out_file = 'final_solution_performance.png'
    plt.savefig(out_file)
    print(f"\nGrafik gespeichert: {out_file}")
    print("Evaluation abgeschlossen.")
