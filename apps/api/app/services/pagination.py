"""The result type returned by every paginated service function."""

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class PageResult[T]:
    """One page of results returned by a list function."""

    items: Sequence[T]
    total: int  # matching records across all pages
    skip: int
    limit: int
