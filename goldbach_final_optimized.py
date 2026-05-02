"""
Experimental Goldbach partition solver.

This module finds a Goldbach partition for a single even integer n > 2.

Important scope limitation:
- This is not a proof of the Goldbach conjecture.
- This is not an exhaustive verification up to a bound.
- For numbers above the deterministic Miller-Rabin range used here, q is a
  probable prime, not a proven prime.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal
import math
import time

import numpy as np


PrimeCertainty = Literal["proven_prime", "probable_prime", "unknown"]
SolverMethod = Literal[
    "python_smart_check",
    "numpy_vectorized_fallback",
    "python_huge_int_fallback",
    "not_found",
]


@dataclass(frozen=True)
class GoldbachResult:
    """Structured result for a single Goldbach-partition search."""

    n: int
    p: int | None
    q: int | None
    elapsed_ms: float
    method: SolverMethod
    q_certainty: PrimeCertainty
    searched_p_limit: int
    checked_candidates: int

    @property
    def found(self) -> bool:
        return self.p is not None and self.q is not None

    def as_tuple(self) -> tuple[int | None, int | None, float, str]:
        """Compatibility helper for the original tuple-style API."""
        return self.p, self.q, self.elapsed_ms, self.method


class GoldbachSolver:
    """Find Goldbach partitions for individual even integers.

    The solver uses:
    1. a scalar smart-check for low-latency hits,
    2. a NumPy vectorized fallback for 64-bit-sized values,
    3. a pure-Python fallback for arbitrary-size integers.

    The search is bounded by `small_primes_limit`. If no partition is found with
    p <= small_primes_limit, the method returns a not_found result. That does
    not disprove the existence of a Goldbach partition.
    """

    # Deterministic for n < 2^64 when used as a Miller-Rabin basis set.
    # See common deterministic Miller-Rabin bounds for 64-bit integers.
    DETERMINISTIC_64BIT_BASES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)

    def __init__(
        self,
        small_primes_limit: int = 2_000_000,
        smart_check_threshold: int = 100,
        batch_size: int = 4096,
        verbose: bool = False,
    ) -> None:
        if small_primes_limit < 10:
            raise ValueError("small_primes_limit must be at least 10.")
        if smart_check_threshold < 1:
            raise ValueError("smart_check_threshold must be at least 1.")
        if batch_size < 1:
            raise ValueError("batch_size must be at least 1.")

        self.small_primes_limit = int(small_primes_limit)
        self.smart_check_threshold = int(smart_check_threshold)
        self.batch_size = int(batch_size)
        self.verbose = verbose

        if self.verbose:
            print(f"[Init] Computing sieve up to {self.small_primes_limit}...")

        self.small_primes = self._sieve_numpy(self.small_primes_limit)

        if self.verbose:
            print(f"[Init] Prepared {len(self.small_primes)} primes.")

        self.fast_filters = (3, 5, 7, 11, 13, 17, 19, 23, 29, 31)
        self.mod_filters = np.array(self.fast_filters, dtype=np.int64)

    @staticmethod
    def _sieve_numpy(limit: int) -> np.ndarray:
        """Return all primes <= limit as a NumPy array."""
        sieve = np.ones(limit + 1, dtype=bool)
        sieve[:2] = False
        sieve[4::2] = False

        for i in range(3, int(math.isqrt(limit)) + 1, 2):
            if sieve[i]:
                sieve[i * i :: 2 * i] = False

        return np.nonzero(sieve)[0]

    @staticmethod
    def _decompose_n_minus_one(n: int) -> tuple[int, int]:
        """Return r, d such that n - 1 = d * 2^r with d odd."""
        d = n - 1
        r = 0
        while d % 2 == 0:
            d //= 2
            r += 1
        return r, d

    def is_probable_prime(self, n: int, bases: tuple[int, ...] | None = None) -> bool:
        """Miller-Rabin probable-prime test.

        For n < 2^64 and the default basis set, this is deterministic for the
        intended range. For larger n it should be treated as probabilistic.
        """
        n = int(n)

        if n < 2:
            return False
        if n in (2, 3):
            return True
        if n % 2 == 0:
            return False

        small_prime_checks = (3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)
        for p in small_prime_checks:
            if n == p:
                return True
            if n % p == 0:
                return False

        selected_bases = bases or self.DETERMINISTIC_64BIT_BASES
        r, d = self._decompose_n_minus_one(n)

        for a in selected_bases:
            if a >= n:
                continue

            x = pow(a, d, n)
            if x in (1, n - 1):
                continue

            for _ in range(r - 1):
                x = pow(x, 2, n)
                if x == n - 1:
                    break
            else:
                return False

        return True

    def prime_certainty_for(self, n: int) -> PrimeCertainty:
        """Return the certainty class for the primality result used here."""
        if n.bit_length() < 64:
            return "proven_prime"
        return "probable_prime"

    def _is_composite_by_fast_filter(self, q: int) -> bool:
        """Cheaply reject q if divisible by one of the configured small primes."""
        for divisor in self.fast_filters:
            if q == divisor:
                return False
            if q % divisor == 0:
                return True
        return False

    def solve(self, n: int) -> GoldbachResult:
        """Find a Goldbach partition p + q = n for one even integer n > 2."""
        n = int(n)
        if n <= 2 or n % 2 != 0:
            raise ValueError("Goldbach search requires an even integer n > 2.")

        t0 = time.perf_counter()
        limit = n // 2
        checked_candidates = 0

        # Phase 1: low-latency scalar search.
        for i in range(min(self.smart_check_threshold, len(self.small_primes))):
            p = int(self.small_primes[i])
            if p > limit:
                break

            q = n - p
            checked_candidates += 1

            if self._is_composite_by_fast_filter(q):
                continue

            if self.is_probable_prime(q):
                return GoldbachResult(
                    n=n,
                    p=p,
                    q=q,
                    elapsed_ms=(time.perf_counter() - t0) * 1000,
                    method="python_smart_check",
                    q_certainty=self.prime_certainty_for(q),
                    searched_p_limit=p,
                    checked_candidates=checked_candidates,
                )

        # Phase 2a: arbitrary-size integer fallback.
        # NumPy int64 cannot represent values beyond 64-bit-like ranges safely.
        if n.bit_length() > 63:
            return self._strategy_python_huge_int(
                n=n,
                start_idx=self.smart_check_threshold,
                start_time=t0,
                initial_checked_candidates=checked_candidates,
            )

        # Phase 2b: NumPy vectorized fallback for deeper 64-bit searches.
        return self._strategy_numpy_vector(
            n=n,
            start_idx=self.smart_check_threshold,
            start_time=t0,
            initial_checked_candidates=checked_candidates,
        )

    def _strategy_python_huge_int(
        self,
        n: int,
        start_idx: int,
        start_time: float,
        initial_checked_candidates: int,
    ) -> GoldbachResult:
        """Pure-Python fallback for integers too large for NumPy int64."""
        limit = n // 2
        checked_candidates = initial_checked_candidates
        last_p = int(self.small_primes[min(start_idx, len(self.small_primes) - 1)])

        for i in range(start_idx, len(self.small_primes)):
            p = int(self.small_primes[i])
            last_p = p
            if p > limit:
                break

            q = n - p
            checked_candidates += 1

            if self._is_composite_by_fast_filter(q):
                continue

            if self.is_probable_prime(q):
                return GoldbachResult(
                    n=n,
                    p=p,
                    q=q,
                    elapsed_ms=(time.perf_counter() - start_time) * 1000,
                    method="python_huge_int_fallback",
                    q_certainty=self.prime_certainty_for(q),
                    searched_p_limit=p,
                    checked_candidates=checked_candidates,
                )

        return GoldbachResult(
            n=n,
            p=None,
            q=None,
            elapsed_ms=(time.perf_counter() - start_time) * 1000,
            method="not_found",
            q_certainty="unknown",
            searched_p_limit=last_p,
            checked_candidates=checked_candidates,
        )

    def _strategy_numpy_vector(
        self,
        n: int,
        start_idx: int,
        start_time: float,
        initial_checked_candidates: int,
    ) -> GoldbachResult:
        """Vectorized fallback for deeper searches within NumPy-safe range."""
        limit = n // 2
        idx = start_idx
        checked_candidates = initial_checked_candidates
        last_p = int(self.small_primes[min(idx, len(self.small_primes) - 1)])

        while idx < len(self.small_primes):
            end = min(idx + self.batch_size, len(self.small_primes))
            p_batch = self.small_primes[idx:end]
            if len(p_batch) == 0:
                break

            if int(p_batch[0]) > limit:
                break

            q_batch = n - p_batch
            checked_candidates += len(p_batch)
            last_p = int(p_batch[-1])

            # q divisible by one of the filters is composite, except when q is
            # exactly that small prime.
            remainders = q_batch[:, np.newaxis] % self.mod_filters
            equal_to_filter = q_batch[:, np.newaxis] == self.mod_filters
            mask = np.all((remainders != 0) | equal_to_filter, axis=1)

            candidate_indices = np.nonzero(mask)[0]

            for candidate_idx in candidate_indices:
                p = int(p_batch[candidate_idx])
                q = int(q_batch[candidate_idx])

                if p > limit:
                    break

                if self.is_probable_prime(q):
                    return GoldbachResult(
                        n=n,
                        p=p,
                        q=q,
                        elapsed_ms=(time.perf_counter() - start_time) * 1000,
                        method="numpy_vectorized_fallback",
                        q_certainty=self.prime_certainty_for(q),
                        searched_p_limit=p,
                        checked_candidates=checked_candidates,
                    )

            idx += self.batch_size

        return GoldbachResult(
            n=n,
            p=None,
            q=None,
            elapsed_ms=(time.perf_counter() - start_time) * 1000,
            method="not_found",
            q_certainty="unknown",
            searched_p_limit=last_p,
            checked_candidates=checked_candidates,
        )


if __name__ == "__main__":
    solver = GoldbachSolver(verbose=True)

    test_numbers = [
        4,
        6,
        1_000_000,
        100_000_000,
        10_000_000_000,
        1_000_000_000_000,
        10_000_000_000_000,
    ]

    print("\nStarting Goldbach partition search...")
    print("-" * 110)
    print(
        f"{'n':<18} {'p':<10} {'q':<22} {'ms':<10} "
        f"{'method':<28} {'certainty':<15} {'checks':<8}"
    )
    print("-" * 110)

    for value in test_numbers:
        result = solver.solve(value)

        if result.found:
            assert result.p + result.q == value
            print(
                f"{value:<18} {result.p:<10} {result.q:<22} "
                f"{result.elapsed_ms:<10.4f} {result.method:<28} "
                f"{result.q_certainty:<15} {result.checked_candidates:<8}"
            )
        else:
            print(
                f"{value:<18} {'-':<10} {'-':<22} "
                f"{result.elapsed_ms:<10.4f} {result.method:<28} "
                f"{result.q_certainty:<15} {result.checked_candidates:<8}"
            )
