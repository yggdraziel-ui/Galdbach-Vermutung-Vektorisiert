from benchmarks.benchmark_optimization import (
    PrimeBackend,
    parse_number,
    run_benchmark,
)
from goldbach_final_optimized import GoldbachSolver


def test_parse_number_supports_common_formats():
    assert parse_number("1000") == 1000
    assert parse_number("10^6") == 10**6
    assert parse_number("1e6") == 10**6


def test_prime_backend_counts_calls():
    solver = GoldbachSolver(small_primes_limit=100)
    backend = PrimeBackend(solver)

    assert backend.calls == 0
    assert backend.is_prime_like(97)
    assert backend.calls == 1


def test_benchmark_runs_on_small_number():
    results = run_benchmark(
        numbers=[1_000],
        repeats=1,
        small_primes_limit=1_000,
        prefer_gmpy2=False,
    )

    assert results
    assert {result.strategy for result in results} >= {
        "miller_rabin_only",
        "filtered_miller_rabin_3_filters",
        "filtered_miller_rabin_10_filters",
        "filtered_miller_rabin_14_filters",
        "current_hybrid_solver",
    }

    for result in results:
        assert result.found
        assert result.p + result.q == 1_000
        assert result.elapsed_ms >= 0
        assert result.checked_candidates >= 1
