"""Entry points for extended reviews. Legacy scoring has no implicit project settings."""
import argparse
from pathlib import Path
import re
import subprocess

from .editor import edit
from .editorial import read_input
from .feedback import CONTEXTS
from .languages import LOCALES
from .suggestions import suggest
from .reports import add_diff, render
from .review import EXTENSIONS, EmptyDraft, files, multilingual, review, settings

FORMATS = ('text', 'json', 'sarif', 'github', 'html')


def git(*args):
    return subprocess.check_output(['git', *args], stderr=subprocess.PIPE)


def changed_files(ref):
    if git('rev-parse', '--show-prefix').strip():
        raise ValueError('run diff from the repository root')
    commit = git('rev-parse', '--verify', '--end-of-options', ref + '^{commit}').decode().strip()
    options = ['diff', '--no-ext-diff', '--no-textconv', '--diff-filter=AMR', '--no-color']
    paths = git(*options, '--name-only', '-z', commit, '--').decode().split('\0')
    for name in paths:
        path = Path(name)
        if path.suffix.lower() not in EXTENSIONS or path.is_symlink() or not path.is_file():
            continue
        if not path.resolve().is_relative_to(Path.cwd().resolve()):
            raise ValueError('changed file is outside the checkout')
        patch = git('--literal-pathspecs', *options, '--unified=0', commit, '--', name)
        selected = set()
        for start, count in re.findall(rb'^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@', patch, re.M):
            selected.update(range(int(start), int(start)+int(count or 1)))
        if selected:
            yield path, selected


def review_cli(command, argv):
    parser = argparse.ArgumentParser(prog=f'deslop.py {command}')
    if command == 'multilingual':
        parser.add_argument('editions', metavar='FILE', nargs=3, help='English, French, Spanish in order')
        parser.add_argument('--fr', choices=('fr', 'fr-FR', 'fr-CA'), default='fr')
        parser.add_argument('--es', choices=('es', 'es-419', 'es-MX', 'es-ES'), default='es')
    else:
        parser.add_argument('--lang', choices=LOCALES)
        if command == 'diff':
            parser.add_argument('--base', default='HEAD')
        else:
            parser.add_argument('path')
    parser.add_argument('--context', choices=CONTEXTS)
    parser.add_argument('--config', help='defaults to .slopmonster.toml in the current directory')
    if command == 'edit':
        parser.add_argument('--output', required=True)
    else:
        parser.add_argument('--format', choices=FORMATS, default='text')
    if command == 'review':
        parser.add_argument('--suggest', action='store_true', help='send draft and source to Codex for quoted alternatives')
        parser.add_argument('--source', help='original draft to compare and quote')
    args = parser.parse_args(argv)
    try:
        options = settings(args.config)
        if args.context:
            options['context'] = args.context
        if getattr(args, 'lang', None):
            options['lang'] = args.lang
        if command == 'edit':
            return edit(args.path, args.output, **options)
        if command == 'multilingual':
            options.pop('lang', None)
            if args.editions.count('-') > 1:
                parser.error('only one edition can use stdin')
            rows = multilingual([(path, lang, read_input(path)) for path, lang in
                                 zip(args.editions, ('en', args.fr, args.es))], **options)
        elif command == 'review':
            if args.source == args.path == '-':
                parser.error('only one input may use stdin')
            source = read_input(args.path)
            original = read_input(args.source) if args.source else None
            rows = [review(source, args.path, original=original, **options)]
            if args.suggest:
                suggest(rows[0], source, original)
            if original is not None and args.format == 'html':
                add_diff(rows[0], original, source)
        else:
            items = changed_files(args.base) if command == 'diff' else ((p, None) for p in files(Path(args.path)))
            rows = []
            for path, changed in items:
                source = path.read_text(encoding='utf-8')
                if not source.strip():
                    continue
                try:
                    row = review(source, path, changed=changed, **options)
                except EmptyDraft:
                    continue
                rows.append(row)
            if command == 'scan' and not rows:
                parser.error('no readable drafts found')
        render(rows, args.format)
        return int(any(row['review'] for row in rows))
    except subprocess.TimeoutExpired:
        parser.exit(124, 'review: model call timed out\n')
    except subprocess.CalledProcessError as error:
        if command == 'review':
            parser.exit(2, 'review: Codex call failed\n')
        parser.exit(2, f'{command}: git failed ({error.returncode}). Check the repository and base commit.\n')
    except (ValueError, OSError) as error:
        parser.exit(2, f'{command}: {error}\n')
