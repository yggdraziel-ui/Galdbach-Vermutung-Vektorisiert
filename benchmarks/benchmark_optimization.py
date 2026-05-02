"""
Benchmark-oriented comparison of Goldbach partition search strategies.

Purpose:
- measure runtime improvements,
- count candidate checks,
- count expensive primality-test calls,
- compare baseline vs. filtered strategies,
- optionally use gmpy2 when available.

This is not a mathematical proof tool. It measures solver behavior for selected
single input values.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
import argparse
import csv
import math
import statistics
import time
from typing import Callable, Iterable

from goldbach_final_optimized import GoldbachSolver


try:
    import gmpy2  # type: ignore
except ImportError:  # pragma: no cover - depends on optional local install
    gmpy2 = None


@dataclass(frozen=True)
class StrategyResult:
    strategy: str
    n: int
    found: bool
    p: int | None
    q: int | None
    elapsed_ms: float
    checked_candidates: int
    primality_calls: int
    q_certainty: str
    backend: str

    def to_csv_row(self) -> dict[str, object]:
        row = asdict(self)
        row["n_digits"] = len(str(self.n))
        return row


class PrimeBackend:
    """Primality backend wrapper that counts expensive calls."""

    def __init__(self, solver: GoldbachSolver, prefer_gmpy2: bool = False) -> None:
        self.solver = solver
        self.prefer_gmpy2 = prefer_gmpy2 and gmpy2 is not None
        self.calls = 0

    @property
    def name(self) -> str:
        if self.prefer_gmpy2:
            return "gmpy2"
        return "python_miller_rabin"

    def reset(self) -> None:
        self.calls = 0

    def is_prime_like(self, n: int) -> bool:
        self.calls += 1

        if self.prefer_gmpy2:
            # gmpy2.is_prime returns 0 for composite, 1 for probably prime,
            # 2 for definitely prime in some ranges.
            return int(gmpy2.is_prime(n)) > 0

        return self.solver.is_probable_prime(n)


def solve_miller_rabin_only(
    n: int,
    solver: GoldbachSolver,
    prime_backend: PrimeBackend,
) -> StrategyResult:
    """Check every prime p and run Miller-Rabin for every q = n - p."""
    started = time.perf_counter()
    checked_candidates = 0

    for raw_p in solver.small_primes:
        p = int(raw_p)
        if p > n // 2:
            break

        q = n - p
        checked_candidates += 1

        if prime_backend.is_prime_like(q):
            return StrategyResult(
                strategy="miller_rabin_only",
                n=n,
                found=True,
                p=p,
                q=q,
                elapsed_ms=(time.perf_counter() - started) * 1000,
                checked_candidates=checked_candidates,
                primality_calls=prime_backend.calls,
                q_certainty=solver.prime_certainty_for(q),
                backend=prime_backend.name,
            )

    return StrategyResult(
        strategy="miller_rabin_only",
        n=n,
        found=False,
        p=None,
        q=None,
        elapsed_ms=(time.perf_counter() - started) * 1000,
        checked_candidates=checked_candidates,
        primality_calls=prime_backend.calls,
        q_certainty="unknown",
        backend=prime_backend.name,
    )


def solve_filtered_miller_rabin(
    n: int,
    solver: GoldbachSolver,
    prime_backend: PrimeBackend,
    filters: tuple[int, ...],
) -> StrategyResult:
    """Cheaply filter q by small divisors before primality testing."""
    started = time.perf_counter()
    checked_candidates = 0

    for raw_p in solver.small_primes:
        p = int(raw_p)
        if p > n // 2:
            break

        q = n - p
        checked_candidates += 1

        is_composite = False
        for divisor in filters:
            if q == divisor:
                is_composite = False
                break
            if q % divisor == 0:
                is_composite = True
                break

        if is_composite:
            continue

        if prime_backend.is_prime_like(q):
            return StrategyResult(
                strategy=f"filtered_miller_rabin_{len(filters)}_filters",
                n=n,
                found=True,
                p=p,
                q=q,
                elapsed_ms=(time.perf_counter() - started) * 1000,
                checked_candidates=checked_candidates,
                primality_calls=prime_backend.calls,
                q_certainty=solver.prime_certainty_for(q),
                backend=prime_backend.name,
            )

    return StrategyResult(
        strategy=f"filtered_miller_rabin_{len(filters)}_filters",
        n=n,
        found=False,
        p=None,
        q=None,
        elapsed_ms=(time.perf_counter() - started) * 1000,
        checked_candidates=checked_candidates,
        primality_calls=prime_backend.calls,
        q_certainty="unknown",
        backend=prime_backend.name,
    )


def solve_current_hybrid(
    n: int,
    solver: GoldbachSolver,
    prime_backend: PrimeBackend,
) -> StrategyResult:
    """Use the production solver and report comparable metrics.

    Note:
    The current production solver uses its own internal primality method. The
    backend parameter is accepted only so the result table has a consistent
    backend field.
    """
    started = time.perf_counter()
    result = solver.solve(n)

    return StrategyResult(
        strategy="current_hybrid_solver",
        n=n,
        found=result.found,
        p=result.p,
        q=result.q,
        elapsed_ms=(time.perf_counter() - started) * 1000,
        checked_candidates=result.checked_candidates,
        primality_calls=-1,
        q_certainty=result.q_certainty,
        backend="solver_internal",
    )


def median_strategy_result(results: list[StrategyResult]) -> StrategyResult:
    """Return the result whose elapsed time is closest to the median runtime."""
    median_ms = statistics.median(item.elapsed_ms for item in results)
    return min(results, key=lambda item: abs(item.elapsed_ms - median_ms))


def run_benchmark(
    numbers: Iterable[int],
    repeats: int,
    small_primes_limit: int,
    prefer_gmpy2: bool,
) -> list[StrategyResult]:
    solver = GoldbachSolver(small_primes_limit=small_primes_limit)

    filter_sets = [
        (3, 5, 7),
        (3, 5, 7, 11, 13, 17, 19, 23, 29, 31),
        (3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47),
    ]

    all_results: list[StrategyResult] = []

    for n in numbers:
        strategy_runs: list[tuple[str, Callable[[], StrategyResult]]] = []

        backend = PrimeBackend(solver, prefer_gmpy2=prefer_gmpy2)
        strategy_runs.append(
            (
                "miller_rabin_only",
                lambda n=n, backend=backend: solve_miller_rabin_only(n, solver, backend),
            )
        )

        for filters in filter_sets:
            backend = PrimeBackend(solver, prefer_gmpy2=prefer_gmpy2)
            strategy_runs.append(
                (
                    f"filtered_miller_rabin_{len(filters)}_filters",
                    lambda n=n, backend=backend, filters=filters: solve_filtered_miller_rabin(
                        n, solver, backend, filters
                    ),
                )
            )

        backend = PrimeBackend(solver, prefer_gmpy2=prefer_gmpy2)
        strategy_runs.append(
            (
                "current_hybrid_solver",
                lambda n=n, backend=backend: solve_current_hybrid(n, solver, backend),
            )
        )

        for _, run_strategy in strategy_runs:
            repeated_results: list[StrategyResult] = []
            for _ in range(repeats):
                # The PrimeBackend is closed over in the lambda, so we need to
                # reset it before each measurement when the lambda uses it.
                closure = getattr(run_strategy, "__closure__", None)
                if closure:
                    for cell in closure:
                        obj = cell.cell_contents
                        if isinstance(obj, PrimeBackend):
                            obj.reset()

                repeated_results.append(run_strategy())

            all_results.append(median_strategy_result(repeated_results))

    return all_results


def write_csv(results: list[StrategyResult], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "strategy",
        "backend",
        "n",
        "n_digits",
        "found",
        "p",
        "q",
        "elapsed_ms",
        "checked_candidates",
        "primality_calls",
        "q_certainty",
    ]

    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for result in results:
            writer.writerow(result.to_csv_row())


def print_table(results: list[StrategyResult]) -> None:
    print()
    print(
        f"{'strategy':<34} {'backend':<18} {'digits':>6} "
        f"{'ms':>10} {'checks':>8} {'prime_calls':>12} {'p':>8} {'certainty':>15}"
    )
    print("-" * 120)

    for result in results:
        print(
            f"{result.strategy:<34} {result.backend:<18} {len(str(result.n)):>6} "
            f"{result.elapsed_ms:>10.4f} {result.checked_candidates:>8} "
            f"{result.primality_calls:>12} {str(result.p):>8} {result.q_certainty:>15}"
        )


def parse_number(value: str) -> int:
    """Parse values like 10^18, 1e18 or plain decimal integers."""
    value = value.strip().lower()

    if "^" in value:
        base, exponent = value.split("^", maxsplit=1)
        return int(base) ** int(exponent)

    if "e" in value:
        return int(float(value))

    return int(value)


def default_numbers() -> list[int]:
    return [
        10**6,
        10**9,
        10**12,
        10**18,
        10**50,
        10**100,
    ]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Benchmark Goldbach solver strategies for selected single numbers."
    )
    parser.add_argument(
        "--numbers",
        nargs="*",
        default=None,
        help="Numbers to benchmark. Supports plain integers, 10^18 and 1e18.",
    )
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--small-primes-limit", type=int, default=2_000_000)
    parser.add_argument("--output", default="benchmark_results/goldbach_optimization.csv")
    parser.add_argument(
        "--use-gmpy2",
        action="store_true",
        help="Use gmpy2.is_prime where available for benchmark strategies.",
    )

    args = parser.parse_args()

    if args.repeats < 1:
        raise ValueError("--repeats must be at least 1")

    numbers = [parse_number(item) for item in args.numbers] if args.numbers else default_numbers()

    if args.use_gmpy2 and gmpy2 is None:
        print("gmpy2 was requested but is not installed. Falling back to Python Miller-Rabin.")

    results = run_benchmark(
        numbers=numbers,
        repeats=args.repeats,
        small_primes_limit=args.small_primes_limit,
        prefer_gmpy2=args.use_gmpy2,
    )

    print_table(results)
    write_csv(results, Path(args.output))
    print(f"\nWrote CSV results to: {args.output}")


if __name__ == "__main__":
    main()
