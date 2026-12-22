"""Persistent, read-only snapshots of generated diplomas, shared by GUI and CLI."""
import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from html import escape

import pymupdf

OUTPUTS = ("print_names.pdf", "print_names_first.pdf", "print_names_rest.pdf")


@contextmanager
def archive(output):
    output.mkdir(exist_ok=True, parents=True)
    with closing(sqlite3.connect(output / "pdf-history.sqlite3", timeout=30)) as db:
        with db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS pdfs (
                id INTEGER PRIMARY KEY, created TEXT NOT NULL, name TEXT NOT NULL,
                count INTEGER NOT NULL, pdf BLOB NOT NULL)""")
            if db.execute("PRAGMA user_version").fetchone()[0] == 0:
                for name in OUTPUTS:
                    path = output / name
                    if path.is_file():
                        raw = path.read_bytes()
                        try:
                            with pymupdf.open(stream=raw, filetype="pdf") as doc:
                                pages = len(doc)
                        except (RuntimeError, ValueError):
                            continue
                        when = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc)
                        record(db, name, pages, raw, when)
                db.execute("PRAGMA user_version=1")
            yield db


def record(db, name, count, raw, when):
    return db.execute("INSERT INTO pdfs(created,name,count,pdf) VALUES (?,?,?,?)",
               (when.isoformat(), name, count, raw)).lastrowid


def history_page(output):
    with archive(output) as db:
        rows = db.execute("SELECT id,created,name,count FROM pdfs ORDER BY created DESC,id DESC").fetchall()
    table = []
    for key, stamp, name, count in rows:
        local = datetime.fromisoformat(stamp).astimezone().strftime("%Y-%m-%d %H:%M:%S")
        table.append(f'<tr><td>{local}</td><td>{escape(name)}</td><td>{count}</td>'
                     f'<td><a href="/history/{key}" target="_blank" rel="noopener">Open / print</a>'
                     f' · <a href="/history/{key}" download="{escape(name)}">Download</a></td></tr>')
    body = ('<table><thead><tr><th>Generated (local time)</th><th>PDF</th><th>Diplomas</th>'
            '<th>Actions</th></tr></thead><tbody>' + ''.join(table) + '</tbody></table>') if rows else '<p>No batch PDFs have been generated yet.</p>'
    return ('''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>PDF history</title>
<link rel="stylesheet" href="/editor.css"><link rel="stylesheet" href="/history.css"><header><h1>PDF history</h1><a href="/">Diploma Generator</a></header>
<section class="batch"><p>Each page represents one medalist. Counts show generated diplomas.</p>
<a href="/history">Refresh</a>''' + body + '</section></html>').encode()


def archived_pdf(output, key):
    with archive(output) as db:
        return db.execute("SELECT pdf FROM pdfs WHERE id=?", (key,)).fetchone()
