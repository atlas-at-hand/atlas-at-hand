"""Work that runs in processes of its own."""

import pytest

from atlas.derivations.mexico_city.work import aside, spread


def test_a_step_aside_gives_its_result_when_asked_and_may_spread_itself():
    big = "x" * 1_000_000
    first, second = aside(lambda: big), aside(lambda: spread(lambda i: i * i, 5))
    assert spread(lambda i: -i, 3) == [0, -1, -2]
    assert second() == [0, 1, 4, 9, 16] and first() == big


def test_a_step_aside_that_fails_says_so():
    failing = aside(lambda: 1 / 0)
    with pytest.raises(RuntimeError, match="ZeroDivisionError"):
        failing()
