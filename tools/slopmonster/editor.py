"""Line review with explicit save to a new file. Never execute embedded terminal controls."""
from pathlib import Path
from .review import review


def safe(text):
    return ''.join(ch if ch.isprintable() else repr(ch)[1:-1] for ch in text)


def edit(path, output, **options):
    source = Path(path).read_bytes().decode('utf-8')
    lines = source.splitlines(keepends=True)
    history = []
    done = set()
    try:
        while True:
            result = review(''.join(lines), path, **options)
            remaining = [f for f in result['findings'] if f['line'] not in done]
            item = remaining[0] if remaining else None
            print(f"\n{result['score']}/6 · {len(remaining)} remaining · {len(history)} decisions")
            if item:
                n = item['line']
                current = lines[n-1]
                raw = current.rstrip('\r\n')
                print(f'L{n}  {safe(raw)}')
                for other in remaining:
                    if other['line'] == n:
                        print('  ' + safe(other['message']))
                proposal = next((f['suggestion'] for f in remaining
                                 if f['line'] == n and 'suggestion' in f), None)
                if proposal:
                    print('  → ' + safe(proposal))
            key = input('[a]ccept [r]eject [e]dit [u]ndo [s]ave [q]uit > ').strip().lower()
            if key == 'q':
                return 0
            if key == 's':
                final = ''.join(lines)
                check = review(final, path, original=source, **options)
                for change in check['changes']:
                    print(safe(' '.join(change['changes'])))
                if check['changes'] and input('Tracked facts changed. Type SAVE to keep this draft > ') != 'SAVE':
                    continue
                with Path(output).open('xb') as stream:
                    stream.write(final.encode('utf-8'))
                print(f"Saved {output} · {check['score']}/6")
                return int(check['review'])
            if key == 'u' and history:
                index, previous = history.pop()
                lines[index-1] = previous
                done.remove(index)
            elif item and key in ('r', 'a', 'e'):
                if key == 'a' and proposal is None:
                    print('No literal edit available. Edit or reject this line.')
                    continue
                replacement = input('New line > ') if key == 'e' else proposal if key == 'a' else raw
                history.append((n, current))
                done.add(n)
                lines[n-1] = replacement + current[len(raw):]
    except (EOFError, KeyboardInterrupt):
        print('Cancelled without saving.')
        return 0
