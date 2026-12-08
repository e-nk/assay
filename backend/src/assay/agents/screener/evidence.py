def normalise(text: str) -> str:
    """Collapse whitespace and ignore case, so line breaks don't break a quote."""
    return " ".join(text.split()).casefold()


def find_missing_quotes(quotes: list[str], cv_text: str) -> list[str]:
    """Return every quote that does not appear in the CV."""
    cv = normalise(cv_text)
    return [q for q in quotes if normalise(q) not in cv]
