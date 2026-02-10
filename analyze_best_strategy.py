import pandas as pd
import numpy as np

def analyze_best_strategies():
    # Load dataset
    try:
        df = pd.read_csv("goldbach_synergy_benchmark.csv")
    except FileNotFoundError:
        print("Error: goldbach_synergy_benchmark.csv not found.")
        return

    # Create a 'Range' column for grouping (10^6, 10^7, 10^8)
    # We map n to its closest power of 10
    df['log_n'] = np.log10(df['n']).astype(int)
    df['magnitude'] = 10 ** df['log_n']
    
    # Clean up method names to group similar variants if needed, 
    # but here we want to distinguish specific strategies.
    
    # We want to find the median time and success rate for each method per magnitude
    grouped = df.groupby(['magnitude', 'method'])
    
    stats = grouped.agg({
        'time_sec': ['median', 'mean', 'std', 'count'],
        'prime_tests': ['median']
    })
    
    # Flatten columns
    stats.columns = ['_'.join(col).strip() for col in stats.columns.values]
    stats = stats.reset_index()
    
    # Convert seconds to microseconds for readability
    stats['median_us'] = stats['time_sec_median'] * 1e6
    
    magnitudes = sorted(stats['magnitude'].unique())
    
    print("=== BEST STRATEGY ANALYSIS PER RANGE ===")
    
    for mag in magnitudes:
        print(f"\nRange 10^{int(np.log10(mag))} (n ≈ {mag:,}):")
        
        # Filter for this range
        sub = stats[stats['magnitude'] == mag].copy()
        
        # Sort by median time (fastest first)
        sub = sub.sort_values('time_sec_median')
        
        # Display ranking
        rank = 1
        for _, row in sub.iterrows():
            method_name = row['method']
            time_us = row['median_us']
            tests = row['prime_tests_median']
            count = row['time_sec_count']
            
            # Additional context based on method type
            note = ""
            if "twin" in method_name:
                note = "(Best Case Scenario)"
            elif "sym_only" in method_name:
                note = "(Lucky Case)"
            elif "vec" in method_name and "then" in method_name:
                note = "(Robust Fallback)"
                
            print(f"  {rank}. {method_name:<25} : {time_us:>8.2f} µs  (Tests: {tests:>5.1f}) {note}")
            rank += 1
            
        # Determine overall recommendation for this range
        # Usually 'synergy_vec' handles all cases. 
        # But looking at the stats, we want to see if 'from_small' beats 'synergy' on average?
        
    print("\n=== CONCLUSION ===")
    print("Analyzing the trade-off between stochastics (Symmetric) and raw speed (Vector):")
    
    # Pivot to compare specific fallbacks
    # We want to compare 'synergy(sym_then_small)' vs 'synergy_vec(sym_then_vec)'
    fallback_py = stats[stats['method'] == 'synergy(sym_then_small)']
    fallback_vec = stats[stats['method'] == 'synergy_vec(sym_then_vec)']
    
    if not fallback_py.empty and not fallback_vec.empty:
        merged = pd.merge(fallback_py, fallback_vec, on='magnitude', suffixes=('_py', '_vec'))
        print("\nFallback Strategy Comparison (Python vs Vectorized):")
        print(f"{'Range':<15} {'Python (µs)':<15} {'Vector (µs)':<15} {'Improvement':<15}")
        for _, row in merged.iterrows():
            mag = f"10^{int(np.log10(row['magnitude']))}"
            t_py = row['median_us_py']
            t_vec = row['median_us_vec']
            imp = (t_py - t_vec) / t_py * 100
            print(f"{mag:<15} {t_py:<15.2f} {t_vec:<15.2f} {imp:>13.1f}%")

if __name__ == "__main__":
    analyze_best_strategies()
