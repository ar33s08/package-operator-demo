"""Shared validation helpers for API and integration payloads."""


def contains_surrogate(value) -> bool:
    """Return whether any string in a nested payload contains a lone surrogate."""
    stack = [value]
    while stack:
        current = stack.pop()
        if isinstance(current, str):
            if any(0xD800 <= ord(character) <= 0xDFFF for character in current):
                return True
        elif isinstance(current, dict):
            stack.extend(current.keys())
            stack.extend(current.values())
        elif isinstance(current, (list, tuple)):
            stack.extend(current)
    return False
