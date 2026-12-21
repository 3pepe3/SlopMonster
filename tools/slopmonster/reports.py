"""Offline and automation renderers. Escape document content at every output boundary."""
import difflib
from html import escape
import json
from urllib.parse import quote


def diagnostics(row):
    for item in row['findings']:
        message = f"{item['label']} — {item['message']}"
        if item.get('suggestion'):
            message += '\n→ ' + item['suggestion']
        if item.get('source_excerpt'):
            message += f"\nSource L{item['source_line']} · {item['source_excerpt']}"
        if 'editor' in item:
            edit = item['editor']
            message += '\n' + edit['reason']
            if edit['alternative']:
                message += f"\n→ {edit['alternative']}\n“{edit['evidence']}”"
            if edit['question']:
                message += '\n' + edit['question']
        yield item['line'], item['group'], item['blocking'], message
    for change in row['changes']:
        yield change['line'], 'meaning', True, '\n'.join(change['changes'])
    for key, (old, new) in row.get('edition_changes', {}).items():
        yield 1, 'edition', True, f'{key} · {old} → {new}'


def sarif(rows):
    results = []
    for row in rows:
        for line, rule, blocking, message in diagnostics(row):
            results.append(dict(ruleId=rule, level='warning' if blocking else 'note',
                                message={'text': message}, locations=[{'physicalLocation': {
                                    'artifactLocation': {'uri': quote(row['path'])},
                                    'region': {'startLine': line}}}]))
    rules = [{'id': key} for key in sorted({r['ruleId'] for r in results})]
    return {'version': '2.1.0', '$schema': 'https://json.schemastore.org/sarif-2.1.0.json',
            'runs': [{'tool': {'driver': {'name': 'SlopMonster', 'rules': rules}}, 'results': results}]}


def annotation(value, prop=False):
    value = value.replace('%', '%25').replace('\r', '%0D').replace('\n', '%0A')
    return value.replace(':', '%3A').replace(',', '%2C') if prop else value


def html_report(rows):
    parts = ['''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SlopMonster · Editorial review</title>
<style>body{margin:4vw auto;max-width:70rem;padding:0 4vw;color:#173330;background:#faf9f5;
font:17px/1.55 system-ui}h1{font:2.5rem Georgia}h2{overflow-wrap:anywhere}
article{border-top:2px solid #337c69}li{margin:1rem 0}pre,td{white-space:pre-wrap;
overflow-wrap:anywhere}table{width:100%;table-layout:fixed;border-collapse:collapse}
td,th{padding:.75rem;text-align:left;vertical-align:top}td:first-child{background:#ffe5df}
td+td{background:#dff4e6}strong{color:#9e371c}small{color:#385c59}</style>
<h1>SlopMonster · Editorial review</h1>''']
    for row in rows:
        parts.append(f"<article><h2>{escape(row['path'])} · {row['score']}/6</h2>"
                     f"<small>{row['lang']} · {row['scope']} · {row['context']}</small><ol>")
        for line, rule, gate, msg in diagnostics(row):
            parts.append(f"<li><strong>{'Review' if gate else 'Advice'} · L{line} · {rule}</strong>"
                         f"<pre>{escape(msg)}</pre></li>")
        parts.append('</ol>')
        if 'diff' in row:
            parts.append('<table><tr><th>Before</th><th>After</th></tr>')
            for old, new in row['diff']:
                parts.append(f'<tr><td>{escape(old)}</td><td>{escape(new)}</td></tr>')
            parts.append('</table>')
        parts.append('</article>')
    return '\n'.join(parts) + '</html>'


def add_diff(row, original, source):
    a, b = original.splitlines(), source.splitlines()
    row['diff'] = [('\n'.join(a[i:j]), '\n'.join(b[k:end]))
                   for op, i, j, k, end in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
                   if op != 'equal']


def render(rows, fmt):
    if fmt in ('json', 'sarif'):
        print(json.dumps(sarif(rows) if fmt == 'sarif' else rows, ensure_ascii=False, indent=2))
    elif fmt == 'html':
        print(html_report(rows))
    else:
        for row in rows:
            if fmt == 'text':
                print(f"{row['path']} · {row['lang']} · {row['scope']} · {row['score']}/6")
                for change in row['changes']:
                    print(f"- {change['before']}\n+ {change['after']}")
            for line, rule, gate, msg in diagnostics(row):
                if fmt == 'github':
                    level = 'warning' if gate else 'notice'
                    print(f"::{level} file={annotation(row['path'], True)},line={line},title={rule}::{annotation(msg)}")
                else:
                    print(f"  L{line} [{'review' if gate else 'advice'}] {msg}")
