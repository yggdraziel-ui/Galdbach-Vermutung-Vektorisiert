import math

def calculate_goldbach_factor(n):
    """
    Berechnet den Hardy-Littlewood-Koeffizienten für n.
    Faktor > 1.0 bedeutet: n hat MEHR Primzahlpaare als der Durchschnitt (läuft schneller).
    Faktor < 1.0 bedeutet: n hat WENIGER Paare (läuft langsamer).
    
    Formel-Teil: Produkt über p > 2 von (p-1)/(p-2) für alle p, die n teilen.
    """
    
    # Basiskonstante (Twin Prime Constant approx 0.66 * 2 for Goldbach)
    # Wir berechnen hier den relativen Faktor im Vergleich zum "Durchschnitt".
    # Durchschnittliche Dichtekorrektur.
    
    score = 1.0
    
    # Check small primes
    primes = [3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53]
    
    details = []
    
    for p in primes:
        rem = n % p
        if rem == 0:
            # Gute Nachricht: n ist durch p teilbar.
            # Das bedeutet, n - q ist niemals durch p teilbar (außer q=p).
            # Wir "gewinnen" Dichte.
            # Faktor: (p-1)/(p-2)
            factor = (p - 1) / (p - 2)
            score *= factor
            details.append(f"DivBy {p} (x{factor:.2f})")
        else:
            # n ist nicht durch p teilbar.
            # Das ist der Normalfall oder schlecht?
            # Im Standard-Modell ist "nicht teilbar" der Standardfaktor (p-2)/(p-2) * korrektur... 
            # Vereinfacht: Wir betrachten relative Änderungen.
            # Ein Teiler p verdoppelt (bei p=3) fast die Chance.
            pass
            
    return score, details

def analyze_candidates():
    base = 10**300
    offsets = [0, 2, 8, 18]
    
    # Updated iterations based on user data
    results = [
        (0, 69, "Original"),
        (2, 20, "Schnell"),
        (8, 524, "Mittel"),
        (18, 1454, "Langsam")
    ]
    
    print("-" * 100)
    print(f"{'Offset':<8} {'Time (Iter)':<12} {'Mod 3':<8} {'Mod 5':<8} {'Struktur-Score (HL)':<20} {'Faktoren'}")
    print("-" * 100)
    
    for off, iters, label in results:
        n = base + off
        
        score, details = calculate_goldbach_factor(n)
        
        mod3 = n % 3
        mod5 = n % 5
        
        print(f"+{str(off):<7} {str(iters):<12} {mod3:<8} {mod5:<8} {score:<20.4f} {', '.join(details)}")

    print("-" * 100)
    
    # Erklärung
    print("\nErklärung des Musters:")
    print("1. Der 'Score' ist der theoretische Beschleunigungsfaktor.")
    print("   Ein Score von 2.0 bedeutet: Wir erwarten, dass wir doppelt so schnell fertig sind wie normal.")
    print("2. 'Mod 3 = 0' ist der Turbo: Wenn n durch 3 teilbar ist, fallen 50% der Nieten weg.")
    print("   -> +2 und +8 sind durch 3 teilbar. Score ist hoch (x2.0)")
    print("3. Warum ist +8 (524) langsamer als +2 (20), obwohl beide Score 2.0 haben?")
    print("   -> Hier greift die Wahrscheinlichkeit. Obwohl die 'Dichte' hoch ist, kann man Pech haben.")
    print("   -> ABER: +18 ist durch 3 UNTEILBAR (Mod 3 = 1). Score ist niedrig (1.0).")
    print("      Deshalb ist +18 (1454) systematisch schlechter als +2 und +8!")

if __name__ == "__main__":
    analyze_candidates()
