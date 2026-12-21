"""Optional end-to-end test. Run in the MCP environment."""
import asyncio
from pathlib import Path
import sys
from mcp import Client, StdioServerParameters


async def run():
    cli = Path(__file__).resolve().parents[1] / 'tools/deslop.py'
    params = StdioServerParameters(command=sys.executable, args=[str(cli), 'mcp'])
    async with Client(params) as client:
        tools = await client.list_tools()
        assert {t.name for t in tools.tools} == {'score', 'compare', 'editions'}
        result = await client.call_tool('score', {'text': 'Una oferta innovadora.', 'lang': 'es'})
        assert result.structured_content['score'] == 5, result
        result = await client.call_tool('compare', {'original': 'Six nails.', 'edited': 'Seven nails.'})
        assert result.structured_content['changes'], result
        result = await client.call_tool('editions', {'english': 'On Friday.', 'french': 'Vendredi.', 'spanish': 'El lunes.'})
        rows = result.structured_content['editions']
        assert not rows[1]['review'] and rows[2]['edition_changes']['dates']
        invalid = await client.call_tool('score', {'text': 'text', 'lang': 'unknown'})
        assert invalid.is_error and 'invalid language or context' in invalid.content[0].text
    print('MCP stdio session passed')


if __name__ == '__main__':
    asyncio.run(run())
