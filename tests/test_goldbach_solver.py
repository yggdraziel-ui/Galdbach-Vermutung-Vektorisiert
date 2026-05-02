import pytest

from goldbach_final_optimized import GoldbachSolver, GoldbachResult


@pytest.fixture(scope="module")
def solver():
    return GoldbachSolver(small_primes_limit=10_000)


@pytest.mark.parametrize("n", [4, 6, 8, 10, 100, 1_000, 1_000_000])
def test_solver_finds_valid_partition_for_small_even_numbers(solver, n):
    result = solver.solve(n)

    assert isinstance(result, GoldbachResult)
    assert result.found
    assert result.p + result.q == n
    assert solver.is_probable_prime(result.p)
    assert solver.is_probable_prime(result.q)


@pytest.mark.parametrize("n", [-2, 0, 1, 2, 3, 9, 101])
def test_solver_rejects_invalid_inputs(solver, n):
    with pytest.raises(ValueError):
        solver.solve(n)


def test_result_contains_certainty_and_search_metadata(solver):
    result = solver.solve(10**6)

    assert result.q_certainty in {"proven_prime", "probable_prime"}
    assert result.searched_p_limit >= result.p
    assert result.checked_candidates >= 1


def test_tuple_compatibility_helper(solver):
    result = solver.solve(100)

    p, q, elapsed_ms, method = result.as_tuple()

    assert p + q == 100
    assert elapsed_ms >= 0
    assert isinstance(method, str)


def test_huge_integer_path_returns_probable_prime_certainty():
    local_solver = GoldbachSolver(small_primes_limit=50_000)
    result = local_solver.solve(10**20)

    assert result.found
    assert result.p + result.q == 10**20
    assert result.q_certainty == "probable_prime"
