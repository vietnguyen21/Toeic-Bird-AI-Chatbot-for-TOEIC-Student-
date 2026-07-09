import sqlite3
import json
import os
import uuid
import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "local_data.db")


class LocalTable:
    def __init__(self, db: "LocalDB", name: str):
        self._db = db
        self._table = name
        self._select = "*"
        self._filters: List[tuple] = []
        self._order_by: Optional[str] = None
        self._order_desc = False
        self._limit_val: Optional[int] = None
        self._single = False
        self._method: Optional[str] = None
        self._insert_data: Any = None
        self._update_data: Optional[Dict] = None

    def select(self, cols: str = "*") -> "LocalTable":
        self._select = cols
        return self

    def eq(self, col: str, val: Any) -> "LocalTable":
        self._filters.append((col, "=", val))
        return self

    def order(self, col: str, desc: bool = False) -> "LocalTable":
        self._order_by = col
        self._order_desc = desc
        return self

    def limit(self, n: int) -> "LocalTable":
        self._limit_val = n
        return self

    def maybe_single(self) -> "LocalTable":
        self._single = True
        return self

    def insert(self, data: Any) -> "LocalTable":
        self._method = "insert"
        self._insert_data = data
        return self

    def upsert(self, data: Dict[str, Any]) -> "LocalTable":
        self._method = "upsert"
        self._insert_data = data
        return self

    def update(self, data: Dict[str, Any]) -> "LocalTable":
        self._method = "update"
        self._update_data = data
        return self

    def delete(self) -> "LocalTable":
        self._method = "delete"
        return self

    def _build_where(self) -> tuple:
        if not self._filters:
            return "", []
        clauses = []
        params = []
        for col, op, val in self._filters:
            clauses.append(f"{col} {op} ?")
            params.append(self._db._serialize(val))
        return " WHERE " + " AND ".join(clauses), params

    def execute(self) -> "LocalResult":
        if self._method == "insert":
            return self._do_insert()
        if self._method == "upsert":
            return self._do_upsert()
        if self._method == "update":
            return self._do_update()
        if self._method == "delete":
            return self._do_delete()
        return self._do_select()

    def _do_select(self) -> "LocalResult":
        conn = self._db._conn()
        where, params = self._build_where()
        if self._select == "*":
            cols = "*"
        else:
            cols = ", ".join(c.strip() for c in self._select.split(","))
        sql = f"SELECT {cols} FROM {self._table}{where}"
        if self._order_by:
            sql += f" ORDER BY {self._order_by} {'DESC' if self._order_desc else 'ASC'}"
        if self._limit_val is not None:
            sql += f" LIMIT {self._limit_val}"
        cur = conn.execute(sql, params)
        rows = [self._db._row_to_dict(cur, r) for r in cur.fetchall()]
        if self._single:
            return LocalResult(rows[0] if rows else None)
        return LocalResult(rows)

    def _do_insert(self) -> "LocalResult":
        conn = self._db._conn()
        data = self._insert_data
        if isinstance(data, list):
            items = data
        else:
            items = [data]
        inserted = []
        for item in items:
            row = dict(item)
            if "id" not in row:
                row["id"] = str(uuid.uuid4())
            cols = list(row.keys())
            placeholders = ", ".join("?" for _ in cols)
            vals = [self._db._serialize(v) for v in row.values()]
            sql = f"INSERT INTO {self._table} ({', '.join(cols)}) VALUES ({placeholders})"
            conn.execute(sql, vals)
            inserted.append(row)
        conn.commit()
        return LocalResult(inserted[0] if len(inserted) == 1 else inserted)

    def _do_update(self) -> "LocalResult":
        conn = self._db._conn()
        where, params = self._build_where()
        data = dict(self._update_data)

        now_val = data.pop("updated_at", None)
        if now_val == "now":
            data.pop("updated_at", None)
            set_clause = ", ".join(f"{c}=?" for c in data) + ", updated_at=datetime('now')"
        else:
            set_clause = ", ".join(f"{c}=?" for c in data)

        set_vals = [self._db._serialize(v) for v in data.values()]
        sql = f"UPDATE {self._table} SET {set_clause}{where}"
        conn.execute(sql, set_vals + params)
        conn.commit()
        cur = conn.execute(f"SELECT * FROM {self._table}{where}", params)
        rows = [self._db._row_to_dict(cur, r) for r in cur.fetchall()]
        return LocalResult(rows)

    def _do_delete(self) -> "LocalResult":
        conn = self._db._conn()
        where, params = self._build_where()
        sql = f"DELETE FROM {self._table}{where}"
        conn.execute(sql, params)
        conn.commit()
        return LocalResult(None)

    def _do_upsert(self) -> "LocalResult":
        conn = self._db._conn()
        data = self._insert_data
        if isinstance(data, list):
            items = data
        else:
            items = [data]
        results = []
        for item in items:
            row = dict(item)
            if "id" not in row:
                row["id"] = str(uuid.uuid4())
            cols = list(row.keys())
            placeholders = ", ".join("?" for _ in cols)
            vals = [self._db._serialize(v) for v in row.values()]
            col_list = ", ".join(cols)
            updates = ", ".join(f"{c}=excluded.{c}" for c in cols)
            sql = (f"INSERT INTO {self._table} ({col_list}) VALUES ({placeholders}) "
                   f"ON CONFLICT(id) DO UPDATE SET {updates}")
            conn.execute(sql, vals)
            results.append(row)
        conn.commit()
        return LocalResult(results[0] if len(results) == 1 else results)


class LocalResult:
    def __init__(self, data: Any):
        self.data = data


class LocalDB:
    def __init__(self, path: str = DB_PATH):
        self._path = path
        self._connection: Optional[sqlite3.Connection] = None
        self._init_schema()

    def _conn(self) -> sqlite3.Connection:
        if self._connection is None:
            self._connection = sqlite3.connect(self._path)
            self._connection.row_factory = sqlite3.Row
        return self._connection

    def _serialize(self, val: Any) -> Any:
        if isinstance(val, (dict, list)):
            return json.dumps(val)
        return val

    def _deserialize(self, val: Any) -> Any:
        if isinstance(val, str):
            try:
                return json.loads(val)
            except (json.JSONDecodeError, TypeError):
                return val
        return val

    def _row_to_dict(self, cur: sqlite3.Cursor, row: sqlite3.Row) -> Dict[str, Any]:
        result = {}
        for idx, col in enumerate(cur.description):
            result[col[0]] = self._deserialize(row[idx])
        return result

    def table(self, name: str) -> LocalTable:
        return LocalTable(self, name)

    def rpc(self, name: str, params: Dict[str, Any]) -> LocalResult:
        if name == "match_chunks":
            return self._match_chunks(params)
        raise NotImplementedError(f"RPC {name} not implemented in local DB")

    def _match_chunks(self, params: Dict[str, Any]) -> LocalResult:
        conn = self._conn()
        query = params.get("query_embedding")
        match_count = params.get("match_count", 5)
        owner_type = params.get("filter_owner_type")
        user_id = params.get("filter_user_id")
        sql = "SELECT * FROM chunks"
        clauses = []
        p = []
        if owner_type:
            clauses.append("owner_type = ?")
            p.append(owner_type)
        if user_id:
            clauses.append("user_id = ?")
            p.append(user_id)
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += f" LIMIT {match_count}"
        cur = conn.execute(sql, p)
        rows = [self._row_to_dict(cur, r) for r in cur.fetchall()]
        return LocalResult(rows)

    def _init_schema(self):
        conn = self._conn()
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS user_profiles (
            id TEXT PRIMARY KEY,
            user_code TEXT UNIQUE NOT NULL,
            display_name TEXT,
            level TEXT DEFAULT 'B1_beginner',
            goal TEXT DEFAULT 'TOEIC_foundation',
            preferred_language TEXT DEFAULT 'vi_en',
            auth_user_id TEXT,
            password_hash TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS chat_history (
            id TEXT PRIMARY KEY,
            session_id TEXT NOT NULL,
            input_type TEXT NOT NULL,
            question TEXT,
            extracted_text TEXT,
            answer TEXT,
            skill TEXT,
            toeic_part TEXT,
            answer_mode TEXT,
            retrieved_chunks TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS sessions (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            title TEXT DEFAULT 'Trò chuyện mới',
            summary TEXT,
            state TEXT DEFAULT '{}',
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS learning_memory (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            memory_type TEXT NOT NULL,
            content TEXT,
            importance INTEGER DEFAULT 1,
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS quizzes (
            id TEXT PRIMARY KEY,
            user_id TEXT,
            title TEXT NOT NULL,
            part_type TEXT NOT NULL,
            num_questions INTEGER NOT NULL,
            source_image_url TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS quiz_questions (
            id TEXT PRIMARY KEY,
            quiz_id TEXT,
            question_number INTEGER,
            question_text TEXT,
            options TEXT,
            correct_answer TEXT,
            part_type TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS chunks (
            id TEXT PRIMARY KEY,
            document_id TEXT,
            owner_type TEXT,
            user_id TEXT,
            chunk_text TEXT,
            chunk_index INTEGER,
            level TEXT,
            skill TEXT,
            toeic_part TEXT,
            tags TEXT,
            embedding TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        );
        INSERT OR IGNORE INTO user_profiles (id, user_code, display_name, password_hash)
        VALUES ('seed-family', 'family_user_01', 'Family User 01',
        '$2b$12$kMgZvJn8QOoAToVUZmrdluLfch0g5wipTM7fC5ZtxYhdQnQyAADOi');
        """)
        conn.commit()
        # Migration: add session_id, drop old user_id
        try:
            conn.execute("ALTER TABLE chat_history ADD COLUMN session_id TEXT")
            conn.commit()
        except Exception:
            pass
        try:
            conn.execute("ALTER TABLE chat_history DROP COLUMN user_id")
            conn.commit()
        except Exception:
            pass
        # Migration: add summary and state to sessions
        try:
            conn.execute("ALTER TABLE sessions ADD COLUMN summary TEXT")
            conn.commit()
        except Exception:
            pass
        try:
            conn.execute("ALTER TABLE sessions ADD COLUMN state TEXT DEFAULT '{}'")
            conn.commit()
        except Exception:
            pass
        # Migration: make quizzes.user_id nullable
        try:
            info = conn.execute("PRAGMA table_info(quizzes)").fetchall()
            user_id_col = next((c for c in info if c[1] == 'user_id'), None)
            if user_id_col and user_id_col[3] == 1:  # notnull flag
                conn.execute("""
                CREATE TABLE quizzes_new (
                    id TEXT PRIMARY KEY,
                    user_id TEXT,
                    title TEXT NOT NULL,
                    part_type TEXT NOT NULL,
                    num_questions INTEGER NOT NULL,
                    source_image_url TEXT,
                    created_at TEXT DEFAULT (datetime('now'))
                )
                """)
                conn.execute("INSERT INTO quizzes_new SELECT * FROM quizzes")
                conn.execute("DROP TABLE quizzes")
                conn.execute("ALTER TABLE quizzes_new RENAME TO quizzes")
                conn.commit()
                logger.info("Migrated quizzes.user_id to nullable")
        except Exception:
            pass
        logger.info(f"Local SQLite database initialized at {self._path}")


local_db = LocalDB()
