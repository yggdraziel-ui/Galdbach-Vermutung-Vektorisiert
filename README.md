# Goldbach-Vermutung – experimenteller Partition-Solver

Dieses Repository enthält einen experimentellen Python-Solver zum Finden einzelner
Goldbach-Zerlegungen:

```text
n = p + q
```

für gerade Zahlen `n > 2`, wobei `p` und `q` Primzahlen sind.

## Wichtige Abgrenzung

Dieses Projekt ist **kein Beweis** der Goldbachschen Vermutung.

Es ist außerdem **keine lückenlose numerische Verifikation** aller geraden Zahlen
bis zu einer Schranke `N`.

Das Projekt untersucht stattdessen:

- wie schnell für eine einzelne gerade Zahl `n` eine Goldbach-Partition gefunden werden kann,
- welche Rolle Vorfilterung, Miller-Rabin und NumPy-Vektorisierung spielen,
- wie sich die Suche bei sehr großen Einzelwerten verhält.

Für sehr große Zahlen liefert der Miller-Rabin-Test in dieser Implementierung eine
**wahrscheinliche Primzahlentscheidung** (`probable_prime`), keinen formalen
Primzahlbeweis.

## Algorithmische Idee

Der Solver verwendet eine hybride Strategie:

1. **Python Smart-Check**
   - prüft zunächst kleine Primzahlen `p`,
   - berechnet `q = n - p`,
   - verwirft offensichtlich zusammengesetzte `q` durch kleine Modulo-Filter,
   - prüft verbleibende Kandidaten mit Miller-Rabin.

2. **NumPy Vectorized Fallback**
   - für tiefere Suchen im 64-Bit-nahen Bereich,
   - filtert Kandidatenblöcke per Broadcasting gegen kleine Primteiler.

3. **Python Huge-Int Fallback**
   - für Zahlen, die NumPy nicht mehr sicher als `int64` abbilden kann,
   - verwendet reine Python-Integer-Arithmetik.

## Grenzen

Der Solver sucht nur mit den vorberechneten Primzahlen `p <= small_primes_limit`.
Standardmäßig ist:

```python
small_primes_limit = 2_000_000
```

Wenn innerhalb dieses Bereichs keine Zerlegung gefunden wird, bedeutet das nicht,
dass keine Goldbach-Zerlegung existiert. Es bedeutet nur, dass mit dieser
Suchgrenze keine gefunden wurde.

## Installation

```bash
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

Unter Linux/macOS:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Nutzung

```bash
python goldbach_final_optimized.py
```

Oder programmatisch:

```python
from goldbach_final_optimized import GoldbachSolver

solver = GoldbachSolver()
result = solver.solve(10**18)

if result.found:
    print(result.p, result.q, result.q_certainty)
else:
    print("Keine Zerlegung innerhalb der Suchgrenze gefunden.")
```

## Tests

```bash
pytest
```

## Projektstatus

Experimentell. Die Implementierung ist geeignet für Performance- und
Machbarkeitsuntersuchungen, aber nicht für mathematische Beweisführung.

## Benchmark-Optimierung

Der technische Kernnutzen dieses Projekts liegt in der Reduktion der Durchlaufzeit
bei der Suche einzelner Goldbach-Partitionen.

Dafür gibt es ein separates Benchmark-Modul:

```bash
python benchmarks/benchmark_optimization.py
```

Es vergleicht mehrere Strategien:

- Miller-Rabin ohne Vorfilter,
- gefilterter Miller-Rabin mit unterschiedlich großen Filterlisten,
- aktueller Hybrid-Solver,
- optional `gmpy2` als schnelleres Primality-Backend.

Gemessen werden:

- Laufzeit in Millisekunden,
- geprüfte Kandidaten,
- Anzahl teurer Primzahltests,
- gefundener `p`-Wert,
- Certainty-Klasse des Ergebnisses.

Die Ergebnisse werden als CSV unter `benchmark_results/` abgelegt.
