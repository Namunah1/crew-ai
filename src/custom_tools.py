"""
Custom tools for travel planning using free providers
Tools: web_search (via DuckDuckGo), calculator
"""
from typing import Annotated, Literal

Operator = Literal["+", "-", "*", "/"]


def web_search_raw(query: str) -> str:
    """
    Raw web search using DuckDuckGo - call this directly from agent code.
    Returns search results as a formatted string.
    """
    try:
        from duckduckgo_search import DDGS
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=5))
        if not results:
            return "No results found."
        formatted = []
        for r in results:
            formatted.append(f"Title: {r.get('title','')}\nSnippet: {r.get('body','')}\nURL: {r.get('href','')}")
        return "\n\n".join(formatted)
    except Exception as e:
        return f"Search unavailable: {str(e)}. Providing recommendations from knowledge base."


def transport_search_raw(query: str) -> str:
    """Search for transportation options."""
    return web_search_raw(f"{query} transport flights trains buses booking prices")


def accommodation_search_raw(query: str) -> str:
    """Search for accommodation options."""
    return web_search_raw(f"{query} hotels accommodation resorts booking rates")


def attraction_search_raw(destination: str) -> str:
    """Search for attractions and activities."""
    return web_search_raw(f"top attractions things to do in {destination} tourist guide")


# LangChain @tool versions for compatibility (used nowhere directly in agents now)
try:
    from langchain_core.tools import tool

    @tool("web_search")
    def web_search(query: str) -> str:
        """Search the web for travel information using DuckDuckGo."""
        return web_search_raw(query)

    @tool("calculator")
    def calculator(a: float, b: float, operator: Annotated[Operator, "operator"]) -> float | str:
        """Perform basic arithmetic operations."""
        if operator == "+":
            return a + b
        elif operator == "-":
            return a - b
        elif operator == "*":
            return a * b
        elif operator == "/":
            if b == 0:
                return "Error: Cannot divide by zero"
            return round(a / b, 2)
        return "Invalid operator"

except ImportError:
    pass
