# Goldbach-Vermutung: Vektorisierungs- & Optimierungs-Dokumentation

## Projektübersicht
Ziel dieses Projekts war die algorithmische Optimierung zur Überprüfung der Goldbach-Vermutung (`n = p + q`) für große gerade Zahlen. Wir untersuchten verschiedene Strategien (Symmetrisch, Linear, Vectorisiert) und deren Skalierungseigenschaften.

---

## 1. Iterations-Historie & Erkenntnisse

### Phase 1: Grundlegende Ansätze
Zu Beginn wurden verschiedene Suchstrategien implementiert:
*   **Twin-Check**: Prüfung, ob `n/2` Primzahl ist (nur erfolgreich bei 2*p).
*   **Symmetric Search**: Suche von der Mitte `n/2` nach außen. Idee: Primzahlen sind um die Mitte dichter?
    *   *Ergebnis*: Statistisch ineffizient, da kleine Primzahlen (am Anfang des Zahlenstrahls) viel dichter liegen als große.
*   **Linear Search**: Iteration durch kleine Primzahlen `p` (3, 5, 7...) und Prüfung von `q = n - p`.
    *   *Ergebnis*: Beste Basis-Strategie. Schnellstes Finden eines Paares.

### Phase 2: Vektorisierung (NumPy vs. Python)
Wir verglichen eine reine Python-Schleife mit einer NumPy-Implementierung.
*   **Problem**: Bei kleinen `n` (< $10^8$) ist der Overhead von NumPy (Array-Erstellung) größer als der Gewinn.
*   **Lösung**: Batch-Verarbeitung. Wir testen Kandidaten in Blöcken (z.B. 4096 Stück).
*   **Optimierung**: "Modulo-Broadcasting".
    *   Anstatt `is_prime(n-p)` für jeden Kandidaten aufzurufen, berechnen wir `Q = n - P_batch`.
    *   Wir filtern `Q` parallel gegen sehr kleine Primzahlen (3, 5, 7, ... 31).
    *   Nur Kandidaten, die *nicht* durch diese teilbar sind, werden dem teuren `is_prime` Test unterzogen.

### Phase 3: Optimierung & Threshold-Analyse
Wir stellten die Frage: "Ab wann lohnt sich die Vektorisierung?"
*   Ein Skalierungs-Benchmark (`bench_optimize_synergy.py`) wurde durchgeführt.
*   **Crossover-Point**: Zwischen $100.000.000$ ($10^8$) und $500.000.000$.
*   Unterhalb dieses Wertes ist die native Python-Schleife schneller.
*   Oberhalb skaliert NumPy deutlich besser.

### Phase 4: High-Magnitude Test ($10^{10}$ bis $10^{13}$)
Wir validierten die Hypothese bei sehr großen Zahlen.
*   Bei $10^{13}$ (10 Billionen) ist die vektorisierte Methode ca. **1.7x schneller**.
*   Grund: Der skalare Primzahltest (`is_prime(q)`) wird teurer, je größer `q` wird. Die Vektorisierung spart ca. 80% dieser Aufrufe ein.

---

## 2. Messergebnisse (Zusammenfassung)

Die folgende Tabelle fasst die Performance-Daten aus den verschiedenen Phasen zusammen (in Millisekunden):

| n (Magnitude) | Python Linear (ms) | NumPy Vector (ms) | Speedup | Strategie-Sieger |
| :--- | :--- | :--- | :--- | :--- |
| $10^6$ | **0.07** | 0.15 | 0.46x | Python |
| $10^7$ | **0.08** | 0.16 | 0.50x | Python |
| $10^8$ | 0.45 | **0.40** | 1.12x | **Übergang** |
| $10^9$ | 1.20 | **0.75** | 1.60x | Vector |
| $10^{10}$ | 3.58 | **2.22** | 1.61x | Vector |
| $10^{11}$ | 11.12 | **6.79** | 1.64x | Vector |
| $10^{12}$ | 33.07 | **19.73** | 1.68x | Vector |
| $10^{13}$ | 104.92 | **62.90** | 1.67x | Vector |

---

## 3. Implementierte Lösung

Die finale Klasse `GoldbachSolver` (in `goldbach_final_optimized.py`) implementiert einen intelligenten Switch:

```python
if n < 100_000_000:
    # Geringer Overhead, schnelle Iteration
    return self._strategy_python_linear(n)
else:
    # Massives Vorfiltern durch NumPy Broadcasting
    return self._strategy_numpy_vector(n)
```

Diese garantiert optimale Performance über den gesamten Zahlenraum (Stand: Vektorisierung).

## 4. Phase 5: Analyse & Sukzessive Verbesserung (Best Practice Review)

Obwohl die vektorisierte Lösung schneller ist als die naive Python-Lösung, zeigt eine Code-Review nach "Best Practice"-Standard ein massives Optimierungspotenzial im **Primzahltest** selbst.

### Problem-Analyse
Der aktuelle `is_prime_scalar` nutzt **Trial Division** bis $\sqrt{q}$.
*   Bei $q \approx 10^{13}$ ist $\sqrt{q} \approx 3.162.277$.
*   Das bedeutet im Worst Case ca. 3 Millionen Modulo-Operationen in Python.
*   Selbst wenn die Vektorisierung die Anzahl der Kandidaten auf 4-5 reduziert, summieren sich diese teuren Checks auf (~60ms).

### Optimierungs-Hypothese (Miller-Rabin)
Standard in der Kryptographie und bei High-Performance-Math-Libraries für Zahlen dieser Größe ist der **Miller-Rabin-Test**.
*   Komplexität: $O(k \log^3 n)$ (Polylogarithmisch) statt $O(\sqrt{n})$ (Exponentiell bezogen auf die Stellenanzahl).
*   Für `n < 2^64` ist der Test deterministisch, wenn man gegen die Basen `[2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37]` prüft.
*   **Erwartung**: Reduktion der Check-Zeit von Millisekunden auf Mikrosekunden.

### Messergebnis (Miller-Rabin)
Die Implementierung von Miller-Rabin brachte einen radikalen Leistungsschub:
*   Zeit für $10^{13}$: Reduziert von **60 ms auf 0.05 ms**.
*   Faktor: **~1200x schneller**.
*   Konsequenz: Die Vektorisierung verlor ihren Vorteil bei "normalen" Zahlen, da der Primzahltest nun so schnell war, dass der NumPy-Overhead dominiert.

---

## 5. Phase 6: Statistische Analyse & Hybrid-Strategie

Bei der Validierung fiel eine Schein-Anomalie auf: $n=10^{10}$ war reproduzierbar langsamer als $n=10^{13}$.
*   $10^{13}$: 0.08 ms
*   $10^{10}$: 0.12 ms

### Ursachenforschung ("Das statistische Rauschen")
Die Analyse zeigte, dass dies kein algorithmisches Problem war, sondern an der **Position des ersten passenden Primzahl-Partners** lag.
*   Bei $10^{13}$ war schon $p=29$ (die 9. Primzahl) ein Treffer. Iterationen: 9.
*   Bei $10^{10}$ musste bis $p=71$ (die 19. Primzahl) gesucht werden. Iterationen: 19.
*   Da jeder Check konstant ca. 6 µs dauert, skaliert die Gesamtzeit linear mit der Anzahl der Fehlversuche.

### Die Hybrid-Lösung (Smart-Check + Fallback)
Um sowohl schnelle Treffer (Latenz) als auch tiefe Suchen (Durchsatz) optimal zu bedienen, wurde eine **Hybrid-Strategie** entwickelt:

1.  **Phase 1: Python Smart-Check (Latenz)**
    *   Prüft die ersten 100 Primzahlen sequentiell in Python.
    *   Optimierung: Ein simpler Modulo-Filter (`q % 3, q % 5...`) verwirft 80% der Kandidaten *bevor* Miller-Rabin aufgerufen wird.
    *   Deckt >98% aller Fälle in < 0.1 ms ab.

2.  **Phase 2: Vectorized Fallback (Durchsatz)**
    *   Findet Phase 1 nichts, schaltet das System auf NumPy-Vektorisierung um.
    *   Hier werden Tausende Kandidaten parallel gefiltert.
    *   Startet ab der 101. Primzahl ("Point Even").

---

## 6. Phase 7: Extrembereich ($10^{14}$ bis $10^{18}$) & Anomalien

Ein Stresstest bis zur 64-Bit-Grenze ($10^{18}$) lieferte finale Erkenntnisse über die Skalierbarkeit.

### Ergebnisse
| Magnitude | Ø Checks (Avg) | Max Checks (Worst Case) | Fazit |
| :--- | :--- | :--- | :--- |
| $10^{14}$ | 18.0 | 135 | Stabil |
| $10^{15}$ | 19.8 | **355** | **Anomalie (Deep Gap)** |
| $10^{16}$ | 20.5 | 198 | Stabil |
| $10^{17}$ | 21.7 | 159 | Stabil |
| $10^{18}$ | 23.3 | 172 | Stabil |

### Erkenntnis zur Anomalie
*   Durchschnittlich wächst der Aufwand kaum (nur ca. 23 Checks bei $10^{18}$).
*   Aber: Es treten statistische Ausreißer auf (z.B. bei $10^{15}$ bis zu 355 Checks).
*   **Bestätigung der Strategie:** Genau für diese Ausreißer (>100 Checks) ist der **Vectorized Fallback** essenziell. Er fängt die "Stubborn Numbers" ab und verhindert spürbare Lags.

---

## 7. Finales Fazit

Die finale Implementierung ist **State-of-the-Art** für CPU-basierte Einzelverifikation.
*   **Technologie:** Python + NumPy + Miller-Rabin (Deterministisch).
*   **Performance:** ~0.05 ms für fast alle Zahlen bis $10^{18}$.
*   **Robustheit:** Hybrid-Fallback fängt statistische Ausreißer ab.
*   **Hardware:** Reine CPU-Lösung (GPU lohnt sich aufgrund PCIe-Latenz nicht für Einzelzahlen).

Die Grafiken `final_solution_performance.png` und `extreme_scale_analysis.png` belegen die Stabilität der Lösung.
