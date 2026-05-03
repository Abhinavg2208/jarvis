"""Web search and URL opening."""
import webbrowser


def web_search(query: str) -> str:
    try:
        try:
            from ddgs import DDGS  # new package name
        except ImportError:
            from duckduckgo_search import DDGS  # legacy
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=6))
        if not results:
            return "No results."
        return "\n".join(
            f"{i+1}. {r.get('title','')}\n{r.get('body','')[:300]}"
            for i, r in enumerate(results)
        )
    except Exception as e:
        return f"Search error: {e}"


def open_url(url: str) -> str:
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    webbrowser.open(url)
    return f"Opened {url}"
