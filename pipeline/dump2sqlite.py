#!/usr/bin/env python3
"""Stream the Jabbithole PostgreSQL dump into SQLite, without ever loading it whole.

python3 dump2sqlite.py jabbithole-data-reloaded-users-free.sql jabbithole.sqlite

Every COPY block becomes a table with untyped columns (values stay text). Tables with user
accounts, characters, comments and screenshots are skipped.
"""
import re, sqlite3, sys

SKIP = {'users', 'characters', 'character_achievements', 'user_comments', 'user_screenshots',
        'user_comment_votes', 'schema_migrations'}
ESC = {'n': '\n', 't': '\t', 'r': '\r', '\\': '\\'}


def unescape(v):
    if v == '\\N':
        return None
    if '\\' not in v:
        return v
    return re.sub(r'\\(.)', lambda m: ESC.get(m.group(1), m.group(1)), v)


def main(dump, out):
    db = sqlite3.connect(out)
    db.execute('PRAGMA journal_mode=OFF')
    db.execute('PRAGMA synchronous=OFF')
    table = insert = None
    rows, count = [], 0
    with open(dump, encoding='utf-8', errors='replace') as f:
        for line in f:
            if table is None:
                m = re.match(r'COPY (\w+) \((.*)\) FROM stdin;', line) if line.startswith('COPY ') else None
                if m:
                    table = m.group(1)
                    cols = [c.strip().strip('"') for c in m.group(2).split(',')]
                    insert = None
                    if table not in SKIP:
                        db.execute(f'DROP TABLE IF EXISTS "{table}"')
                        db.execute(f'CREATE TABLE "{table}" ({",".join(chr(34) + c + chr(34) for c in cols)})')
                        insert = f'INSERT INTO "{table}" VALUES ({",".join("?" * len(cols))})'
                    count = 0
                continue
            if line.startswith('\\.'):
                if insert:
                    db.executemany(insert, rows)
                    print(table, count, flush=True)
                table, rows = None, []
                continue
            if insert:
                rows.append([unescape(p) for p in line.rstrip('\n').split('\t')])
                count += 1
                if len(rows) >= 50000:
                    db.executemany(insert, rows)
                    rows = []
    db.commit()
    db.close()


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
