"""Rank uploaded passages locally and read their original text on demand."""
import re


COMMON = set("a an the in on at to for and of my our notes please from is are does did what why how explain tell me can you about write give this that with as which do according".split())


def passages(text):
    heading, page, start, offset = "", None, 0, 0
    for line in text.splitlines(keepends=True):
        label = line.strip()
        marker = re.fullmatch(r"--- Page (\d+) ---", label)
        section = label.startswith("#") or re.match(r"^(?:chapter|module|unit)\s+\w+", label, re.I)
        if marker or section:
            if text[start:offset].strip():
                yield heading, page, start, offset - start
            if marker:
                page, start = int(marker[1]), offset + len(line)
            else:
                heading, start = label.lstrip("# ")[:160], offset
        offset += len(line)
        while offset - start >= 1400:
            end = text.rfind(" ", start + 700, start + 1400)
            end = start + 1400 if end < 0 else end + 1
            yield heading, page, start, end - start
            start = end
    if text[start:].strip() or not offset:
        yield heading, page, start, len(text) - start


class PassageSearch:
    def __init__(self, db):
        self.db = db

    def find(self, query, limit=4, material_id=None, *, ranked=False):
        tokens = list(dict.fromkeys(w for w in re.findall(r"[^\W_]+", query.casefold())
                                    if w not in COMMON))[:24]
        with self.db.connection() as conn:
            pending = """SELECT id,title,raw_text FROM uploaded_materials m WHERE NOT EXISTS
                         (SELECT 1 FROM passage_locations p WHERE p.material_id=m.id)"""
            if conn.execute("SELECT EXISTS(" + pending + ")").fetchone()[0]:
                conn.execute("BEGIN IMMEDIATE")
                for row in conn.execute(pending):
                    text = row["raw_text"]
                    for heading, page, pos, length in passages(text):
                        loc = conn.execute("INSERT INTO passage_locations(material_id,heading,page,start_at,length) "
                                           "VALUES (?,?,?,?,?)", (row["id"],heading,page,pos,length))
                        conn.execute("INSERT INTO passage_search(rowid,title,heading,body) VALUES (?,?,?,?)",
                                     (loc.lastrowid,row["title"],heading,text[pos:pos+length]))
                    if not conn.execute("SELECT 1 FROM passage_locations WHERE material_id=?", (row["id"],)).fetchone():
                        conn.execute("INSERT INTO passage_locations(material_id,heading,start_at,length) VALUES (?,'',0,0)", (row["id"],))
            sql = """SELECT m.title,p.heading,p.page,p.start_at,
                     substr(m.raw_text,p.start_at+1,p.length) AS excerpt
                     FROM passage_locations p JOIN uploaded_materials m ON m.id=p.material_id """
            if material_id is not None and not ranked:
                rows = conn.execute(sql+"WHERE m.id=? AND p.length>0 ORDER BY p.start_at LIMIT ?", (material_id,limit))
            elif tokens:
                match = " OR ".join('"'+term+'"' for term in tokens)
                scope = " AND p.material_id=?" if material_id is not None else ""
                parameters = (match, material_id, limit) if material_id is not None else (match, limit)
                rows = conn.execute(sql + "JOIN passage_search ON passage_search.rowid=p.id WHERE passage_search MATCH ?"
                                    + scope + " ORDER BY bm25(passage_search,3,4,1),m.id DESC,p.start_at LIMIT ?", parameters)
            else:
                return ""
            parts = []
            for row in rows:
                label = row["title"]
                if row["heading"] and row["heading"] != label:
                    label += " / " + row["heading"]
                if row["page"]:
                    label += f" / page {row['page']}"
                parts.append(f"[{len(parts)+1}] {label}\n{row['excerpt'].strip()}")
            return "\n\n".join(parts)
