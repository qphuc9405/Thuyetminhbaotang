#!/usr/bin/env python3
"""Bundle tracked source plus portable RAG assets; exclude visitor data/secrets."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'museum-guide/backend'))
from app.config import Settings
from sqlalchemy.engine import make_url


def snapshot(source: Path, destination: Path, *, knowledge: bool = False):
    destination.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(source.as_uri() + '?mode=ro', uri=True) as src:
        with sqlite3.connect(destination) as target:
            src.backup(target)
            if knowledge:
                tables = {row[0] for row in target.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                # Knowledge archives can contain legacy chat tables; remove their rows.
                for name in ('chat_messages', 'narrations', 'visitor_accounts', 'visitor_sessions',
                             'visitor_tickets', 'chat_feedback', 'editorial_entries'):
                    if name in tables:
                        target.execute('DELETE FROM "' + name + '"')
                target.commit()
                target.execute('VACUUM')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.expanduser().resolve()
    if output.exists():
        parser.error('Output already exists; choose another filename to preserve existing archives.')
    settings = Settings()
    source_db = Path(make_url(settings.database_url).database).resolve()
    vector = settings.vector_db_path.resolve()
    for required in (source_db, vector / 'chroma.sqlite3',
                     settings.embedding_path / 'onnx/model.onnx', settings.embedding_path / 'tokenizer.json'):
        if not required.is_file():
            parser.error('Missing required RAG asset: ' + str(required))
    for voice in (settings.tts_voice_vi, settings.tts_voice_en, settings.tts_voice_zh):
        if not (settings.tts_voice_dir / (voice + '.onnx')).is_file():
            parser.error('Missing Piper voice: ' + voice)
    tracked = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT).decode().split('\0')
    files: dict[str, Path] = {}
    for name in filter(None, tracked):
        path = ROOT / name
        if not path.is_file():
            continue
        if (path.name.startswith('.env') and path.name != '.env.example') or path.suffix == '.log':
            raise SystemExit('Refusing private tracked file: ' + name)
        if any(part in ('.git', '.venv', 'node_modules', 'runtime') for part in Path(name).parts):
            raise SystemExit('Refusing runtime tracked path: ' + name)
        files[name] = path
    for folder, target in ((settings.embedding_path, 'museum-guide/data/models/e5'),
                           (settings.tts_voice_dir, 'museum-guide/data/models/piper')):
        for path in folder.rglob('*'):
            if path.is_file() and not any(p.startswith('.') for p in path.relative_to(folder).parts):
                files[target + '/' + path.relative_to(folder).as_posix()] = path
    output.parent.mkdir(parents=True, exist_ok=True)
    partial = output.with_suffix(output.suffix + '.partial')
    try:
        with tempfile.TemporaryDirectory(prefix='museum-handover-') as temp:
            temp = Path(temp)
            db = temp / 'museum-guide.db'
            snapshot(source_db, db, knowledge=True)
            files['museum-guide/data/acceptance/museum-guide.db'] = db
            with sqlite3.connect(db) as knowledge:
                for (relative,) in knowledge.execute('SELECT image_path FROM images'):
                    path = ROOT / 'museum-guide' / relative
                    if not path.is_file() or not path.resolve().is_relative_to(ROOT / 'museum-guide'):
                        raise SystemExit('Missing or nonportable image path: ' + relative)
                    files['museum-guide/' + relative] = path
            # Also remove legacy chat rows from the repository's baseline database in the ZIP.
            baseline = temp / 'baseline.db'
            snapshot(ROOT / 'museum-guide/data/museum.db', baseline, knowledge=True)
            files['museum-guide/data/museum.db'] = baseline
            for path in vector.rglob('*'):
                if not path.is_file() or path.name.endswith(('-wal', '-shm', '.lock')):
                    continue
                relative = path.relative_to(vector).as_posix()
                if path.name == 'chroma.sqlite3':
                    saved = temp / 'chroma.sqlite3'
                    snapshot(path, saved)
                else:
                    saved = path
                files['museum-guide/data/acceptance/chroma/' + relative] = saved
            env = (ROOT / 'museum-guide/backend/.env.example').read_text()
            env += '\n# Kho RAG trong ZIP; đường dẫn tính từ museum-guide/backend.\n'
            env += 'DATABASE_URL=sqlite:///../data/acceptance/museum-guide.db\n'
            env += 'VECTOR_DB_PATH=../data/acceptance/chroma\n'
            records = []
            with ZipFile(partial, 'w', ZIP_DEFLATED, compresslevel=5) as archive:
                for name, path in sorted(files.items()):
                    if path.is_symlink():
                        if not path.resolve().is_relative_to(ROOT):
                            raise SystemExit('Refusing symlink outside project: ' + name)
                        data = os.readlink(path).encode()
                        entry = ZipInfo('Thuyetminhbaotang/' + name)
                        entry.create_system = 3
                        entry.external_attr = 0o120777 << 16
                        archive.writestr(entry, data)
                    else:
                        data = path.read_bytes()
                        archive.write(path, 'Thuyetminhbaotang/' + name)
                    records.append({'path': name, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()})
                data = env.encode()
                archive.writestr('Thuyetminhbaotang/BUNDLE_ENV.example', data)
                records.append({'path': 'BUNDLE_ENV.example', 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()})
                manifest = {'commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT).decode().strip(),
                            'excluded': ['credentials', 'visitor data', 'chat history', 'installed dependencies', '.git'],
                            'files': records}
                archive.writestr('Thuyetminhbaotang/BUNDLE_MANIFEST.json', json.dumps(manifest, ensure_ascii=False, indent=2))
        os.replace(partial, output)
    finally:
        partial.unlink(missing_ok=True)
    digest = hashlib.sha256()
    with output.open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(block)
    output.with_suffix(output.suffix + '.sha256').write_text(digest.hexdigest() + '  ' + output.name + '\n')
    print(f'Created {output} ({output.stat().st_size / 1024**2:.1f} MiB), {len(records)} files')


if __name__ == '__main__':
    main()
