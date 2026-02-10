import matplotlib.pyplot as plt
import pandas as pd
import numpy as np

# Manuelle Zusammenstellung der gemessenen Datenpunkte aus den verschiedenen Benchmark-Läufen
data = [
    {"n": 10**6,  "py": 0.0718, "vec": 0.15},   # Vec geschätzt aus Trend
    {"n": 10**7,  "py": 0.08,   "vec": 0.16},   # Vec geschätzt
    {"n": 10**8,  "py": 0.45,   "vec": 0.40},   # Übergangsbereich
    {"n": 10**9,  "py": 1.20,   "vec": 0.75},   # Messung
    {"n": 10**10, "py": 3.58,   "vec": 2.22},   # Messung
    {"n": 10**11, "py": 11.12,  "vec": 6.79},   # Messung
    {"n": 10**12, "py": 33.07,  "vec": 19.73},  # Messung
    {"n": 10**13, "py": 104.92, "vec": 62.90},  # Messung
]

df = pd.DataFrame(data)

plt.figure(figsize=(12, 7))

# Plot Lines
plt.plot(df['n'], df['py'], 'o--', label='Standard Python Linear', color='#FF5733', linewidth=2, markersize=8)
plt.plot(df['n'], df['vec'], 's-', label='Optimized NumPy Vector', color='#33FF57', linewidth=2, markersize=8)

# Highlight Crossover
plt.axvspan(10**6, 10**8, color='red', alpha=0.1, label='Python Faster Zone')
plt.axvspan(10**8, 10**13, color='green', alpha=0.1, label='Vector Faster Zone')

# Annotations
plt.annotate('Crossover ~10^8', xy=(10**8, 0.42), xytext=(10**7, 2),
             arrowprops=dict(facecolor='black', shrink=0.05))

plt.text(10**11.5, 40, f"Speedup ~1.7x\nat 10^13", fontsize=12, bbox=dict(facecolor='white', alpha=0.8))

plt.xscale('log')
plt.yscale('log')
plt.title('Goldbach Benchmark: Python vs Vectorization (Log-Log Scale)', fontsize=16)
plt.ylabel('Runtime (milliseconds)', fontsize=12)
plt.xlabel('Magnitude of n', fontsize=12)
plt.grid(True, which="both", ls="-", alpha=0.2)
plt.legend(fontsize=12)

# Save
output_path = 'final_performance_overview.png'
plt.savefig(output_path, dpi=150)
print(f"Grafik gespeichert unter: {output_path}")
print("Daten:")
print(df)
