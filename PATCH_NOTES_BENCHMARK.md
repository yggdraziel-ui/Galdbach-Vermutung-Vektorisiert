# Benchmark-Optimierungspaket

Dieses Paket ergänzt das Repository um einen klaren Benchmark-Fokus.

## Enthaltene Dateien

- `benchmarks/benchmark_optimization.py`
- `benchmarks/README.md`
- `tests/test_benchmark_optimization.py`
- aktualisierte `requirements.txt`
- aktualisierte `.gitignore`
- `README_BENCHMARK_SECTION.md` als Abschnitt zum Einfügen in die bestehende README

## Einspielen

Vom Repository-Root:

```powershell
Expand-Archive -Path .\goldbach_benchmark_optimization_package.zip -DestinationPath . -Force
```

Dann den Abschnitt aus `README_BENCHMARK_SECTION.md` ans Ende von `README.md` anhängen.

Danach:

```powershell
pip install -r requirements.txt
pytest
python benchmarks/benchmark_optimization.py --repeats 3
```

Commit:

```powershell
git add .
git commit -m "Add benchmark optimization metrics"
git push
```
