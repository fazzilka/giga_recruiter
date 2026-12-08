def vacancy_identity(url):
    """Sber numeric ID is stable across trailing slashes and title redirects."""
    import re
    from urllib.parse import urlsplit

    parsed = urlsplit(url or "")
    match = re.search(r"(?:/|-)(\d+)/?$", parsed.path)
    return (
        (parsed.hostname, match.group(1))
        if match
        else (parsed.hostname, parsed.path.rstrip("/"))
    )


def same_vacancy(left, right):
    if left.get("url") and right.get("url"):
        return vacancy_identity(left["url"]) == vacancy_identity(right["url"])
    return bool(
        left.get("summary_id") and left["summary_id"] == right.get("summary_id")
    )
