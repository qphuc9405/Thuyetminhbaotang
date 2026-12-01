#!/usr/bin/env python3
"""Export a knowledge-only snapshot and portable image paths for GitHub users."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'museum-guide/backend'))
from app.config import Settings
from sqlalchemy.engine import make_url


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path)
    args = parser.parse_args()
    source = (args.source or Path(make_url(Settings().database_url).database)).resolve()
    destination = ROOT / 'museum-guide/data/published/museum-guide.db'
    if source == destination:
        parser.error('Source must differ from published destination.')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(source.as_uri() + '?mode=ro', uri=True) as origin:
        with sqlite3.connect(destination) as target:
            origin.backup(target)
            allowed = {'sources', 'chapters', 'images', 'topics', 'relations', 'pages',
                       'chunks', 'events', 'kb_import_documents', 'kb_import_batches',
                       'chat_messages', 'narrations'}
            tables = {r[0] for r in target.execute("select name from sqlite_master where type='table'")}
            if tables - allowed:
                raise SystemExit('Unknown tables: refusing to publish until reviewed.')
            for name in ('chat_messages', 'narrations'):
                if name in tables:
                    target.execute('delete from "' + name + '"')
            for image_id, relative in target.execute('select image_id,image_path from images').fetchall():
                path = ROOT / 'museum-guide' / relative
                if not path.is_file():
                    raise SystemExit('Missing source image: ' + image_id)
                if 'imports' in Path(relative).parts or Path(relative).is_absolute():
                    image = ROOT / 'museum-guide/data/images/published' / path.name
                    image.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(path, image)
                    target.execute('update images set image_path=? where image_id=?',
                                   (image.relative_to(ROOT / 'museum-guide').as_posix(), image_id))
            target.commit()
            target.execute('vacuum')
            counts = {name: target.execute('select count(*) from "' + name + '"').fetchone()[0]
                      for name in ('sources', 'chunks', 'images', 'pages', 'chat_messages', 'narrations')}
            assert target.execute('pragma integrity_check').fetchone()[0] == 'ok'
    metadata = {'counts': counts, 'sha256': hashlib.sha256(destination.read_bytes()).hexdigest(),
                'privacy': 'No chats, generated narration history, visitor accounts, sessions or tickets.',
                'note': 'Includes pending-review chunks; indexing filters ineligible sources. Image cards are attributed metadata.'}
    destination.with_suffix('.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(metadata, ensure_ascii=False))


if __name__ == '__main__':
    main()
