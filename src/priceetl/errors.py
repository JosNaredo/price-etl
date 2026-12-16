class FetchError(Exception):
    """A request kept failing after all retries."""


class QualityGateError(Exception):
    """The data quality gate rejected the whole batch; nothing was loaded."""
