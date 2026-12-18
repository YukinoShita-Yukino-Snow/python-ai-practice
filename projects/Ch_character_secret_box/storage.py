"""SQLite 持久化、浏览器隔离、乐观并发控制和请求去重。"""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


def now():
    return datetime.now(timezone.utc).isoformat()


class NotFound(Exception):
    pass


class Conflict(Exception):
    pass


class Store:
    def __init__(self, path):
        self.path = Path(path)

    @contextmanager
    def connection(self):
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def initialize(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as connection:
            connection.execute('PRAGMA journal_mode=WAL')
            connection.execute('''CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY, owner TEXT NOT NULL, create_key TEXT NOT NULL,
                name TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
                revision INTEGER NOT NULL DEFAULT 0, state TEXT NOT NULL,
                UNIQUE(owner, create_key))''')
            connection.execute('''CREATE TABLE IF NOT EXISTS requests (
                session_id TEXT NOT NULL, request_id TEXT NOT NULL, message TEXT NOT NULL,
                reply TEXT NOT NULL, PRIMARY KEY(session_id, request_id))''')
            connection.execute('CREATE INDEX IF NOT EXISTS sessions_owner ON sessions(owner, updated_at)')

    @staticmethod
    def decode(row):
        if not row:
            raise NotFound('会话不存在或已被删除。')
        result = dict(row)
        result['state'] = json.loads(result['state'])
        return result

    def get(self, owner, session_id):
        with self.connection() as connection:
            return self.decode(connection.execute('SELECT * FROM sessions WHERE owner=? AND id=?', (owner, session_id)).fetchone())

    def by_key(self, owner, key):
        with self.connection() as connection:
            row = connection.execute('SELECT * FROM sessions WHERE owner=? AND create_key=?', (owner, key)).fetchone()
            return self.decode(row) if row else None

    def list(self, owner):
        with self.connection() as connection:
            return [self.decode(row) for row in connection.execute(
                'SELECT * FROM sessions WHERE owner=? ORDER BY updated_at DESC, id DESC', (owner,))]

    def create(self, owner, key, state):
        timestamp = now()
        session_id = str(uuid4())
        name = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
        with self.connection() as connection:
            connection.execute('''INSERT OR IGNORE INTO sessions
                (id, owner, create_key, name, created_at, updated_at, state) VALUES (?, ?, ?, ?, ?, ?, ?)''',
                               (session_id, owner, key, name, timestamp, timestamp, json.dumps(state, ensure_ascii=False)))
        return self.by_key(owner, key)

    def cached_reply(self, owner, session_id, request_id, message):
        self.get(owner, session_id)
        with self.connection() as connection:
            cached = connection.execute('SELECT message, reply FROM requests WHERE session_id=? AND request_id=?',
                                        (session_id, request_id)).fetchone()
        if cached and cached['message'] != message:
            raise Conflict('同一个请求编号不能用于不同消息。')
        return cached['reply'] if cached else None

    def save_turn(self, owner, session, request_id, message, reply):
        with self.connection() as connection:
            cursor = connection.execute('''UPDATE sessions SET state=?, revision=revision+1, updated_at=?
                WHERE id=? AND owner=? AND revision=?''',
                (json.dumps(session['state'], ensure_ascii=False), now(), session['id'], owner, session['revision']))
            if cursor.rowcount != 1:
                raise Conflict('会话已在其他页面更新，请刷新后继续。')
            connection.execute('INSERT INTO requests VALUES (?, ?, ?, ?)',
                               (session['id'], request_id, message, reply))

    def delete(self, owner, session_id):
        with self.connection() as connection:
            cursor = connection.execute('DELETE FROM sessions WHERE owner=? AND id=?', (owner, session_id))
            if not cursor.rowcount:
                raise NotFound('会话不存在或已被删除。')
            connection.execute('DELETE FROM requests WHERE session_id=?', (session_id,))


def public_session(session, include_messages=True):
    state = session['state']
    riddle = state['riddle']
    result = {key: session[key] for key in ['id', 'name', 'created_at', 'updated_at', 'revision']}
    result.update(difficulty=state['difficulty'], stats=state['stats'], solved=state['solved'],
                  source=riddle['source'] if riddle else 'local', warning=state['warning'])
    if include_messages:
        result['messages'] = state['messages']
    return result
