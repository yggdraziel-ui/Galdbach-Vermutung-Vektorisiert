import time
import math
import numpy as np
import sys

# Versuche CuPy zu importieren (für GPU Support)
try:
    import cupy as cp
    HAS_GPU = True
    print("[GPU] CuPy erfolgreich importiert. GPU-Beschleunigung aktiv.")
except ImportError:
    HAS_GPU = False
    print("[GPU] CuPy nicht gefunden. Fallback auf CPU.")
except Exception as e:
    HAS_GPU = False
    print(f"[GPU] Fehler bei CuPy Initialisierung: {e}. Fallback auf CPU.")

class GoldbachSolverGPU:
    def __init__(self, small_primes_limit=10_000_000):
        print(f"[Init] Berechne Sieb bis {small_primes_limit}...")
        # Primes auf CPU generieren
        self.small_primes_cpu = self._sieve_numpy(small_primes_limit)
        print(f"[Init] {len(self.small_primes_cpu)} Primzahlen generiert.")
        
        # Modulo-Filter für Vorab-Checks (3, 5, 7 ...)
        self.mod_filters_cpu = np.array([3, 5, 7, 11, 13, 17, 19, 23, 29, 31], dtype=np.int64)
        
        if HAS_GPU:
            print("[Init] Lade Daten in den VRAM (Grafikkartenspeicher)...")
            # Transfer auf GPU
            self.primes_gpu = cp.array(self.small_primes_cpu, dtype=cp.uint64)
            self.mod_filters_gpu = cp.array(self.mod_filters_cpu, dtype=cp.uint64)
            print("[Init] Daten erfolgreich im VRAM.")
        else:
            self.primes_gpu = None
            self.mod_filters_gpu = None

    def _sieve_numpy(self, limit):
        sieve = np.ones(limit + 1, dtype=bool)
        sieve[:2] = False
        sieve[4::2] = False
        for i in range(3, int(math.isqrt(limit)) + 1, 2):
            if sieve[i]:
                sieve[i*i::2*i] = False
        return np.nonzero(sieve)[0].astype(np.uint64)

    def is_prime_mr_scalar(self, n: int) -> bool:
        """Deterministischer Miller-Rabin (CPU optimized)"""
        n = int(n)
        if n < 2: return False
        if n in (2, 3): return True
        if n % 2 == 0: return False
        
        d = n - 1
        r = 0
        while d % 2 == 0:
            d //= 2
            r += 1
            
        for a in [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37]:
            if a >= n: break
            x = pow(a, d, n)
            if x == 1 or x == n - 1: continue
            for _ in range(r - 1):
                x = pow(x, 2, n)
                if x == n - 1: break
            else: return False
        return True

    def solve(self, n):
        if n <= 2 or n % 2 != 0:
            raise ValueError("n muss gerade und > 2 sein")

        start_total = time.perf_counter()
        
        # === PHASE 1: CPU Latenz-Check (Erste 100) ===
        # GPU hat Latenz (Kernel-Launch, Memory-Transfer). 
        # Für einfache Fälle ist die CPU unschlagbar.
        limit = n // 2
        
        check_threshold = 100 
        # Prüfe ersten 100 auf CPU
        for i in range(min(check_threshold, len(self.small_primes_cpu))):
            p = self.small_primes_cpu[i]
            if p > limit: break
            
            # Simple Modulo pre-check on CPU
            q = int(n - p)
            is_comp = False
            for f in [3,5,7,11,13]: # Tiny filter
                if q > f and q % f == 0:
                    is_comp = True
                    break
            if is_comp: continue

            if self.is_prime_mr_scalar(q):
                return int(p), q, (time.perf_counter() - start_total)*1000, "CPU Instant-Check"

        # === PHASE 2: GPU Massen-Check ===
        if HAS_GPU:
            return self._solve_gpu(n, start_total, start_offset=check_threshold)
        else:
            return self._solve_cpu_fallback(n, start_total, start_offset=check_threshold)

    def _solve_gpu(self, n, t0, start_offset):
        # Wir verarbeiten den REST der Primzahlen auf der GPU
        # n auf GPU schieben (als Skalar bzw. 0-dim Array array(n))
        # Aber einfacher: n in Python nutzen und in Kernel/Broadcasting einbauen
        
        batch_size = 1_000_000 # Großes Batch für GPU Auslastung
        total_primes = len(self.primes_gpu)
        limit = n // 2
        
        current_idx = start_offset
        
        while current_idx < total_primes:
            end_idx = min(current_idx + batch_size, total_primes)
            
            # Batch View (kein Copy, nur View auf VRAM)
            p_batch = self.primes_gpu[current_idx:end_idx]
            
            # Abbruch: Wenn kleinstes p im Batch > limit, sind wir fertig
            # (Holen wir uns ein Element auf CPU zum Check)
            first_p = int(p_batch[0]) 
            if first_p > limit:
                break
            
            # 1. BERECHNUNG (GPU)
            # q = n - p
            # Berechne q, aber wir müssen aufpassen mit unsigned underflow, falls p > n 
            # (sollte durch limit nicht passieren)
            q_batch = cp.subtract(n, p_batch) # uint64 safe if n > p
            
            # 2. FILTERING (GPU)
            # Broadcasting Modulo: (Batch, 1) % (1, Filters)
            remainders = q_batch[:, cp.newaxis] % self.mod_filters_gpu
            # Maske: True wo kein Rest 0 ist
            mask = cp.all(remainders != 0, axis=1)
            
            # 3. EXTRAKTION (GPU -> CPU)
            # Wir holen nur die Kandidaten zurück, die den Filter überlebt haben.
            # indices = cp.nonzero(mask)[0] -> gibt Indizes auf GPU
            # candidates = q_batch[mask] -> Filtered Array auf GPU
            
            # Optimierung: Prüfe ob überhaupt welche da sind
            if cp.any(mask):
                # Download nur der Überlebenden (PCIe Transfer minimieren)
                candidates_gpu = q_batch[mask]
                candidates_cpu = cp.asnumpy(candidates_gpu)
                
                # Zugehöriges P brauchen wir auch
                p_of_candidates_cpu = cp.asnumpy(p_batch[mask])
                
                # 4. FINAL CHECK (CPU)
                for i in range(len(candidates_cpu)):
                    q_cand = int(candidates_cpu[i])
                    if self.is_prime_mr_scalar(q_cand):
                        dt = (time.perf_counter() - t0) * 1000
                        return int(p_of_candidates_cpu[i]), q_cand, dt, "GPU High-Throughput"
            
            current_idx += batch_size
            
        return None, None, 0, "Not Found"

    def _solve_cpu_fallback(self, n, t0, start_offset):
        # Fallback wie vorherige optimierte Version
        # ... (vereinfacht für dieses Skript)
        idx = start_offset
        batch_size = 4096
        while idx < len(self.small_primes_cpu):
             # ... Logic wie gehabt ...
             idx += batch_size
        return None, None, 0, "CPU Fallback (Logic skipped for brevity)"

if __name__ == "__main__":
    solver = GoldbachSolverGPU()
    
    test_numbers = [
        10000000000,       # 10^10
        1000000000000,     # 10^12
        10000000000000,    # 10^13
        99999999999971 + 1 # Ungerade Zahl Test (sollte Error werfen oder odd handlen)
    ]
    
    print("\nStarting GPU-Accelerated Goldbach Check...")
    print(f"{'n':<18} {'p':<10} {'q':<18} {'Time (ms)':<10} {'Device'}")
    
    for val in test_numbers:
        if val % 2 != 0: val -= 1 # Fix odd test input
        
        try:
            p, q, dt, dev = solver.solve(val)
            print(f"{val:<18} {p:<10} {q:<18} {dt:<10.3f} {dev}")
        except Exception as e:
            print(f"{val:<18} ERROR: {e}")

