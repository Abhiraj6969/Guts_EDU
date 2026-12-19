"""Lossless text archive with a bounded context window for the tutor."""

import json
import re
import zlib

from storage.database import Database


class CompactMemoryBrain:
    def __init__(self, db: Database, max_raw_turns: int = 24) -> None:
        self.db = db
        self.max_raw_turns = max(2, max_raw_turns)

    def remember(self, role: str, content: str) -> None:
        if not content or not content.strip():
            return
        with self.db.connection() as conn:
            conn.execute("INSERT INTO conversation_memory(role, content) VALUES (?, ?)", (role, content))
            count = conn.execute("SELECT COUNT(*) FROM conversation_memory").fetchone()[0]
            if count > self.max_raw_turns:
                rows = conn.execute(
                    "SELECT id, role, content FROM conversation_memory ORDER BY id LIMIT ?",
                    (count - self.max_raw_turns // 2,),
                ).fetchall()
                turns = [[row["role"], row["content"]] for row in rows]
                packed = zlib.compress(json.dumps(turns, ensure_ascii=False, separators=(",", ":")).encode(), 9)
                conn.execute("INSERT INTO conversation_archive(turns) VALUES (?)", (packed,))
                conn.execute("DELETE FROM conversation_memory WHERE id <= ?", (rows[-1]["id"],))

    def history(self):
        """Yield every retained turn in chronological order, one archive block at a time."""
        with self.db.connection() as conn:
            for row in conn.execute("SELECT turns FROM conversation_archive ORDER BY id"):
                yield from json.loads(zlib.decompress(row[0]))
            for row in conn.execute("SELECT role, content FROM conversation_memory ORDER BY id"):
                yield [row[0], row[1]]

    def turn_count(self):
        with self.db.connection() as db:
            recent=db.execute("SELECT COUNT(*) FROM conversation_memory").fetchone()[0]
            return recent+sum(len(json.loads(zlib.decompress(row[0]))) for row in db.execute("SELECT turns FROM conversation_archive"))

    def _locate(self,db,index):
        if index<0:
            return None
        for row in db.execute("SELECT id,turns FROM conversation_archive ORDER BY id"):
            turns=json.loads(zlib.decompress(row["turns"]))
            if index < len(turns):
                return "archive",row["id"],turns,index
            index-=len(turns)
        row=db.execute("SELECT id,role,content FROM conversation_memory ORDER BY id LIMIT 1 OFFSET ?",(index,)).fetchone()
        return ("recent",row["id"],[[row["role"],row["content"]]],0) if row else None

    def read_turn(self,index):
        with self.db.connection() as db:
            location=self._locate(db,index)
            return tuple(location[2][location[3]]) if location else None

    def change_turn(self,index,original,text):
        with self.db.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            location=self._locate(db,index)
            if not location:
                return False
            kind,key,turns,pos=location
            if tuple(turns[pos])!=original:
                return False
            if kind=="recent":
                if text is None:
                    db.execute("DELETE FROM conversation_memory WHERE id=?",(key,))
                else:
                    db.execute("UPDATE conversation_memory SET content=? WHERE id=?",(text,key))
            else:
                if text is None:
                    turns.pop(pos)
                else:
                    turns[pos][1]=text
                packed=zlib.compress(json.dumps(turns,ensure_ascii=False).encode(),9)
                db.execute("UPDATE conversation_archive SET turns=? WHERE id=?",(packed,key))
            db.execute("DELETE FROM memory_summaries")
            return True

    def clear_history(self):
        with self.db.connection() as db:
            for table in ("conversation_archive","conversation_memory","memory_summaries"):
                db.execute("DELETE FROM "+table)

    def build_memory_context(self, query: str = "") -> str:
        with self.db.connection() as conn:
            recent = conn.execute(
                "SELECT role, content FROM conversation_memory ORDER BY id DESC LIMIT 6"
            ).fetchall()
            legacy = conn.execute("SELECT summary FROM memory_summaries ORDER BY id DESC LIMIT 1").fetchone()
            words = set(re.findall(r"\w{4,}", query.casefold()))
            best_score = -1
            excerpt = ""
            for row in conn.execute("SELECT turns FROM conversation_archive ORDER BY id DESC"):
                turns = json.loads(zlib.decompress(row[0]))
                for i in reversed(range(len(turns))):
                    score = len(words.intersection(re.findall(r"\w{4,}", turns[i][1].casefold())))
                    if score > best_score:
                        best_score = score
                        excerpt = " | ".join(f"{r}: {t[:320]}" for r, t in turns[max(0, i-1):i+2])
                if not words or best_score == len(words):
                    break
        digest = excerpt or (legacy[0][:360] if legacy else "")
        parts = [f"Past Memory Digest: {digest}"] if digest else []
        if recent:
            parts.append("Recent Chat: " + " | ".join(f"{r}: {t[:350]}" for r, t in reversed(recent)))
        return "\n".join(parts)
