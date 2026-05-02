# Benchmark-Optimierung

Dieses Verzeichnis enthält ein separates Benchmark-Modul für die Frage:

> Welche Optimierung senkt die Durchlaufzeit tatsächlich?

Gemessen werden nicht nur Millisekunden, sondern auch:

- geprüfte Kandidaten,
- teure Primzahltest-Aufrufe,
- gefundener `p`-Wert,
- verwendete Strategie,
- Backend (`python_miller_rabin`, optional `gmpy2`, interner Solver).

## Nutzung

Vom Repository-Root aus:

```bash
python benchmarks/benchmark_optimization.py
```

Mit eigenen Zahlen:

```bash
python benchmarks/benchmark_optimization.py --numbers 10^6 10^12 10^18 10^50
```

Mit weniger Wiederholungen:

```bash
python benchmarks/benchmark_optimization.py --repeats 3
```

Mit optionalem `gmpy2`:

```bash
pip install gmpy2
python benchmarks/benchmark_optimization.py --use-gmpy2
```

Die Ergebnisse werden standardmäßig hier gespeichert:

```text
benchmark_results/goldbach_optimization.csv
```

## Bewertungslogik

Ein Laufzeitgewinn ist nur dann belastbar, wenn zusätzlich sichtbar wird, warum
er entsteht. Besonders relevant ist die Spalte `primality_calls`.

Beispielhafte Interpretation:

- weniger `primality_calls` bei ähnlicher Kandidatenzahl: Filterung wirkt,
- gleiche `primality_calls`, aber weniger Zeit: schnelleres Backend wirkt,
- höherer Filteraufwand ohne weniger `primality_calls`: Filterliste ist zu groß,
- frühes kleines `p`: Messwert kann ein günstiger Einzelfall sein.

## Abgrenzung

Die Benchmarks messen Einzelwertsuche. Sie beweisen keine mathematische Aussage
über alle geraden Zahlen.
