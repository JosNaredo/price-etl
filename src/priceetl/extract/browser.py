"""Optional browser-based extraction for pages that need JavaScript or anti-bot handling.

The default extractor (httpx) is faster and lighter, so use this one only when needed.
Requires:  pip install -e ".[browser]"   (SeleniumBase also needs Google Chrome installed).
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from contextlib import AbstractContextManager
from typing import Any

from priceetl.extract.books import RawBook, parse_listing

# lazy from seleniumbase import SB #new python can handle lazy imports

log = logging.getLogger(__name__)

# A factory that returns a context manager yielding a SeleniumBase-like object
SessionFactory = Callable[[], AbstractContextManager[Any]]


def _default_session(headless: bool) -> AbstractContextManager[Any]:
    # imported lazily: the core install does not need SeleniumBase
    try:
        from seleniumbase import SB
    except ImportError as exc:
        raise ImportError(
            'SeleniumBase is not installed. Run: pip install -e ".[browser]"'
        ) from exc
    return SB(headless=headless)


def extract_listing_with_browser(
    start_url: str,
    max_pages: int,
    *,
    headless: bool = True,
    wait_seconds: float = 1.0,
    session_factory: SessionFactory | None = None,
) -> list[RawBook]:
    """Follow catalogue pagination inside ONE browser session and reuse `parse_listing`.

    `session_factory` exists so tests can inject a fake browser; normally it is left empty.
    """
    factory = session_factory or (lambda: _default_session(headless))
    books: list[RawBook] = []
    url: str | None = start_url
    pages = 0
    with factory() as sb:
        while url and pages < max_pages:
            sb.open(url)
            sb.sleep(wait_seconds)  # let scripts finish rendering
            page_books, url = parse_listing(sb.get_page_source(), sb.get_current_url())
            books.extend(page_books)
            pages += 1
            log.info("browser scraped page=%d books_on_page=%d", pages, len(page_books))
    return books