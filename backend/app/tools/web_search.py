"""Web search tool using DuckDuckGo."""

from typing import Any


async def web_search(query: str, config: dict[str, Any] | None = None) -> str:
    """Search the web using DuckDuckGo.

    Args:
        query: The search query
        config: Optional config with 'max_results' (default: 5)

    Returns:
        Formatted search results as a string
    """
    config = config or {}
    max_results = config.get("max_results", 5)

    try:
        from duckduckgo_search import DDGS

        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))

        if not results:
            return "No search results found."

        output_parts = [f"Search results for: {query}\n"]
        for i, result in enumerate(results, 1):
            title = result.get("title", "No title")
            body = result.get("body", "No description")
            href = result.get("href", "")
            output_parts.append(f"{i}. **{title}**\n   {body}\n   URL: {href}\n")

        return "\n".join(output_parts)

    except ImportError:
        return "[Web search unavailable: duckduckgo-search not installed]"
    except Exception as e:
        return f"[Web search failed: {e}]"
