"""Local stdio tools accept content only. No path, model, network or shell operations."""
from functools import wraps
from typing import Any
import argparse
from .editorial import differences
from .languages import base, LOCALES
from .review import review, multilingual


def score(text: str, lang: str = 'en', context: str = 'general', markdown: bool = False) -> dict[str, Any]:
    """Review pasted copy with line-level findings and independent document advice."""
    return review(text, 'draft.md' if markdown else 'draft.txt', lang, context)


def compare(original: str, edited: str, lang: str = 'en') -> dict[str, Any]:
    """Return passages with tracked changes in a same-language rewrite."""
    if lang not in LOCALES[:-1] or not original.strip() or not edited.strip():
        raise ValueError('supply non-empty text and an explicit locale')
    return {'changes': differences(original, edited, base(lang))}


def editions(english: str, french: str, spanish: str) -> dict[str, Any]:
    """Compare tracked facts and scores across three editions of the same copy."""
    return {'editions': multilingual([('en.txt','en',english), ('fr.txt','fr',french), ('es.txt','es',spanish)])}


def mcp_cli(argv):
    parser = argparse.ArgumentParser(prog='deslop.py mcp', description=__doc__)
    parser.parse_args(argv)
    try:
        from mcp.server import MCPServer
        from mcp.server.mcpserver.exceptions import ToolError
    except ImportError:
        parser.exit(2, 'Install requirements-mcp.txt in this Python environment first.\n')
    def expose(tool):
        @wraps(tool)
        def checked(*args, **kwargs):
            try:
                return tool(*args, **kwargs)
            except ValueError as error:
                raise ToolError(str(error)) from error
        return checked

    server = MCPServer('SlopMonster')
    for tool in (score, compare, editions):
        server.tool()(expose(tool))
    server.run(transport='stdio')
    return 0
