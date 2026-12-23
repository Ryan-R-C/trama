"""Shared pytest configuration for Trama's own tests.

It lives here, not in a root ``pytest.ini``, because the repository root is
the template every scaffold copies (RN-206) and ``trama-init`` removes
``_trama_dev/``.
"""

from __future__ import annotations

import pytest


def pytest_configure(config: pytest.Config) -> None:
    # Fail on click deprecations so APIs removed in Click 9 cannot creep back
    # in. Click attributes its DeprecationWarnings to the caller's module, so a
    # module filter alone misses them; match the message too.
    config.addinivalue_line("filterwarnings", "error::DeprecationWarning:click.*")
    config.addinivalue_line(
        "filterwarnings", "error:.*removed in Click:DeprecationWarning"
    )
