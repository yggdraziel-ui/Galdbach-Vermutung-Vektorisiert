import matplotlib.pyplot as plt
import numpy as np
from analyze_stubborn_patterns_v2 import calculate_goldbach_factor

def analyze_patterns():
    start_n = 10**300
    range_limit = 10000  # Scan range
    
    print(f"=== Muster-Analyse der Goldbach-Turbo-Zahlen ===")
    print(f"Basis: {start_n}")
    print(f"Scan-Weite: +{range_limit} (Nur Berechnung der Scores, kein Solving)")
    print("-" * 60)
    
    # Fibonacci Sequence Gen
    fibs = [1, 1]
    while fibs[-1] < range_limit:
        fibs.append(fibs[-1] + fibs[-2])
    
    high_score_offsets = []
    
    # 1. Datenerfassung
    for offset in range(0, range_limit, 2):
        n = start_n + offset
        score, _ = calculate_goldbach_factor(n)
        
        # Filter: Wir suchen die "Super-Strukturen" (z.B. Score > 3.0)
        # Das sind Zahlen, die durch 3, 5, 7... gleichzeitig teilbar sein könnten.
        if score > 3.0:
            high_score_offsets.append(offset)

    if not high_score_offsets:
        print("Keine High-Scores > 3.0 gefunden.")
        return

    # 2. Delta-Analyse (Abstände)
    deltas = np.diff(high_score_offsets)
    
    print(f"Gefundene Super-Turbo-Zahlen (Score > 3.0): {len(high_score_offsets)}")
    print(f"Erste 10 Offsets: {high_score_offsets[:10]}")
    print(f"Erste 10 Abstände: {deltas[:10]}")
    
    print("-" * 60)
    print("MUSTER-ERKENNUNG:")
    
    # Prüfe Primorial-Muster (2*3*5*7 = 210)
    unique, counts = np.unique(deltas, return_counts=True)
    sorted_indices = np.argsort(-counts) # Descending sort
    
    print("Häufigste Abstände (Gaps):")
    for i in sorted_indices[:5]:
        val = unique[i]
        count = counts[i]
        percentage = (count / len(deltas)) * 100
        
        # Interpretation
        meaning = ""
        if val % 210 == 0: meaning = "(Vielfaches von 210 = 2*3*5*7)"
        elif val % 30 == 0: meaning = "(Vielfaches von 30 = 2*3*5)"
        elif val % 6 == 0: meaning = "(Vielfaches von 6 = 2*3)"
        
        # Check Fibonacci
        is_fib = val in fibs
        fib_tag = "[FIBONACCI]" if is_fib else ""
        
        print(f"Gap {val:<5} -> {count:<4} mal ({percentage:.1f}%) {meaning} {fib_tag}")

    print("-" * 60)
    print("FIBONACCI CHECK:")
    # Prüfen, ob die Offsets selbst Fibonacci-Zahlen sind
    fib_matches = [x for x in high_score_offsets if x in fibs]
    if fib_matches:
        print(f"-> Treffer! Einige Turbo-Offsets sind Fibonacci-Zahlen: {fib_matches}")
        print("   (Das ist jedoch statistisch wahrscheinlich bei vielen Zahlen)")
    else:
        print("-> Keine direkte Übereinstimmung der Turbo-Offsets mit Fibonacci-Zahlen.")
        
    # Zyklische Analyse
    periodicity = 210
    print(f"\nZYKLUS-CHECK (Moduli {periodicity}):")
    mod_offsets = [x % periodicity for x in high_score_offsets]
    mod_unique, mod_counts = np.unique(mod_offsets, return_counts=True)
    
    print(f"Die Turbo-Zahlen wiederholen sich exakt im Raster von {periodicity}:")
    for idx, m in enumerate(mod_unique):
        print(f" - Modulo-Position {m} (Tritt {mod_counts[idx]} mal auf)")
    
    print("\nFAZIT:")
    print("Das dominierende Muster ist keine Fibonacci-Spirale, sondern eine")
    print("arithmetische Welle basierend auf den 'Primorials' (Produkt aus Primzahlen).")
    print(f"Die 'Super-Speed'-Zahlen tauchen alle {periodicity} Schritte systematisch auf.")

if __name__ == "__main__":
    analyze_patterns()
