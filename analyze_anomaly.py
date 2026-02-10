import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

# Deine Daten aus der Anfrage
data = [
    {"n": 10**6,      "p": 17, "time_ms": 0.0323},
    {"n": 10**8,      "p": 11, "time_ms": 0.0306},
    {"n": 10**10,     "p": 71, "time_ms": 0.1218}, # Der "Ausreißer"
    {"n": 10**12,     "p": 11, "time_ms": 0.0720},
    {"n": 10**13,     "p": 29, "time_ms": 0.0877},
]

df = pd.DataFrame(data)

# Wir holen uns den Index des gefundenen p (wievielte Primzahl ist es?)
# P: 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71...
# Index (0-basiert in Iteration):
# 17 -> Index 5 (3,5,7,11,13,17 -> 6. Check)
# 11 -> Index 3 (3,5,7,11 -> 4. Check)
# 71 -> Index 19 (ca. 20. Check)

# Liste kleiner Primzahlen zum Index-Finden
primes = [3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83]
df['p_index'] = df['p'].apply(lambda x: primes.index(x) + 1 if x in primes else -1)

# Berechne Zeit pro Check
df['time_per_check'] = df['time_ms'] / df['p_index']

print("ANALYSE DER 'INEFFIZIENZ':")
print(df[['n', 'p', 'p_index', 'time_ms', 'time_per_check']])

# Der "Ausreißer" 10^10 ist nur langsamer, weil p=71 weiter hinten liegt (20. Primzahl).
# Die Zeit pro Check ist extrem konstant!

mean_per_check = df['time_per_check'].mean()
print(f"\nDurchschnittliche Zeit pro Miller-Rabin-Test: {mean_per_check*1000:.2f} µs")

# Plot zur Visualisierung
plt.figure(figsize=(10, 5))
plt.scatter(df['p_index'], df['time_ms'], s=100, c='red', label='Messpunkte')
# Trendlinie
x = np.linspace(0, 25, 100)
plt.plot(x, x * mean_per_check, 'b--', alpha=0.5, label='Lineare Korrelation (Zeit ~ Index)')

plt.title("Analyse: Warum war 10^10 'langsamer'?")
plt.xlabel("Anzahl der geprüften Primzahlen (Index of p)")
plt.ylabel("Gesamtzeit (ms)")
plt.legend()
plt.grid(True)

# Annotations
for i, row in df.iterrows():
    plt.annotate(f"n=10^{int(np.log10(row['n']))}\n(p={int(row['p'])})", 
                 (row['p_index'], row['time_ms']),
                 textcoords="offset points", xytext=(0,10), ha='center')

plt.savefig('analysis_anomaly.png')
print("Grafik 'analysis_anomaly.png' gespeichert.")
