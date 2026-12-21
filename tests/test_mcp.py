"""Optional end-to-end test. Run in the MCP environment."""
import asyncio
from pathlib import Path
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def run():
    cli = Path(__file__).resolve().parents[1] / 'tools/deslop.py'
    params = StdioServerParameters(command=sys.executable, args=[str(cli), 'mcp'])
    async with stdio_client(params) as streams, ClientSession(*streams) as client:
        await client.initialize()
        tools = await client.list_tools()
        assert {t.name for t in tools.tools} == {'score', 'compare', 'editions'}
        result = await client.call_tool('score', {'text': 'Una oferta innovadora.', 'lang': 'es'})
        assert result.structuredContent['score'] == 5, result
        result = await client.call_tool('compare', {'original': 'Six nails.', 'edited': 'Seven nails.'})
        assert result.structuredContent['changes'], result
        result = await client.call_tool('editions', {'english': 'On Friday.', 'french': 'Vendredi.', 'spanish': 'El lunes.'})
        rows = result.structuredContent['editions']
        assert not rows[1]['review'] and rows[2]['edition_changes']['dates']
        invalid = await client.call_tool('score', {'text': 'text', 'lang': 'unknown'})
        assert invalid.isError
    print('MCP stdio session passed')


if __name__ == '__main__':
    asyncio.run(run())
