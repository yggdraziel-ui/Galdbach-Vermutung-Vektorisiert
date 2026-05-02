# Änderungspaket für `yggdraziel-ui/Galdbach-Vermutung-Vektorisiert`

Die GitHub-Integration konnte keinen Branch anlegen:

```text
403 Resource not accessible by integration
```

Dieses Paket enthält die vorgeschlagenen Änderungen als Dateien:

- `goldbach_final_optimized.py`
- `README.md`
- `requirements.txt`
- `tests/test_goldbach_solver.py`
- `.gitignore`

## Lokal einspielen

```bash
git clone https://github.com/yggdraziel-ui/Galdbach-Vermutung-Vektorisiert.git
cd Galdbach-Vermutung-Vektorisiert
git checkout -b cleanup-honest-goldbach-solver
```

Dann die Dateien aus diesem Paket in das Repo kopieren und testen:

```bash
pip install -r requirements.txt
pytest
python goldbach_final_optimized.py
```

Commit und Push:

```bash
git add .
git commit -m "Clarify scope and harden Goldbach solver"
git push -u origin cleanup-honest-goldbach-solver
```

Danach Pull Request auf `main` erstellen.
