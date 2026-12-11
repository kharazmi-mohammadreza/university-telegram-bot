"""OBS-02/OBS-03: RateLimitMiddleware per-user sliding window."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.middlewares.rate_limit import RateLimitMiddleware


def test_rate_limit_counts_requests() -> None:
    m = RateLimitMiddleware(limit_per_minute=2)
    assert m._is_limited(1) is False, "1st request should not be limited"
    assert m._is_limited(1) is False, "2nd request should not be limited"
    assert m._is_limited(1) is True, "3rd request should be limited"


def test_different_users_independent() -> None:
    m = RateLimitMiddleware(limit_per_minute=1)
    assert m._is_limited(1) is False
    assert m._is_limited(2) is False, "User 2 should be independent of user 1"
    assert m._is_limited(1) is True, "User 1 should be limited after 1 hit"


def test_window_100_percent_usage() -> None:
    m = RateLimitMiddleware(limit_per_minute=1)
    m._is_limited(1)
    # Window checks use monotonic time; with limit=1, 2nd hit always limited
    assert m._is_limited(1)


if __name__ == "__main__":
    test_rate_limit_counts_requests()
    test_different_users_independent()
    test_window_100_percent_usage()
    print("OBS-02/OBS-03 tests passed.")