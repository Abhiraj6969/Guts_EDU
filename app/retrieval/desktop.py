"""Dense search for desktop uploads. Existing FTS indices remain available during indexing."""

import asyncio

import httpx

from app.retrieval.documents import embeddings, retrieve
from app.providers.runtime import BASE


class DesktopRetrieval:
    def __init__(self, search, inference_slot, runtime=None):
        self.inference_slot=inference_slot
        self.runtime=runtime
        self.manager = None
        self.search = search
        self.index_slot = asyncio.Semaphore(1)

    def context(self, query, material_id=None):
        scope = " WHERE p.material_id=?" if material_id is not None else ""
        params = (material_id,) if material_id is not None else ()
        with self.search.db.connection() as db:
            ready = db.execute("SELECT EXISTS(SELECT 1 FROM passage_vectors v "
                               "JOIN passage_locations p ON p.id=v.passage_id" + scope + ")", params).fetchone()[0]
            if ready:
                rows = db.execute("""SELECT m.title,p.page,p.heading AS section,
                    substr(m.raw_text,p.start_at+1,p.length) AS body,v.vector
                    FROM passage_locations p JOIN uploaded_materials m ON m.id=p.material_id
                    LEFT JOIN passage_vectors v ON v.passage_id=p.id""" + scope, params).fetchall()
        if not ready:
            return self.search.find(query, material_id=material_id, ranked=True)
        matches = retrieve(rows, query)
        references = []
        for i, r in enumerate(matches, 1):
            location = " / ".join(
                filter(None, (r["title"], r["section"], f"page {r['page']}" if r["page"] else ""))
            )
            references.append(f"[{i}] {location}\n{r['body']}")
        return "\n\n".join(references)

    def compact_lesson(self, material_id):
        """All selected pages fit the prompt. No query embedding or ranking needed."""
        with self.search.db.connection() as db:
            rows = db.execute("""SELECT m.title,p.page,p.heading,
                substr(m.raw_text,p.start_at+1,p.length) AS body
                FROM passage_locations p JOIN uploaded_materials m ON m.id=p.material_id
                WHERE p.material_id=? ORDER BY p.start_at LIMIT 4""", (material_id,)).fetchall()
        if not 0 < len(rows) <= 3:
            return ""
        text = "\n\n".join(f"[{i}] " + " / ".join(filter(None, (r["title"], r["heading"],
                            f"page {r['page']}" if r["page"] else ""))) + "\n" + r["body"]
                            for i,r in enumerate(rows,1))
        return text if len(text) <= 1600 else ""

    def _batch(self, material_id):
        with self.search.db.connection() as db:
            return db.execute(
                """SELECT p.id,substr(m.raw_text,p.start_at+1,p.length) AS body
                FROM passage_locations p JOIN uploaded_materials m ON m.id=p.material_id
                LEFT JOIN passage_vectors v ON v.passage_id=p.id
                WHERE p.material_id=? AND p.length>0 AND v.passage_id IS NULL ORDER BY p.id LIMIT 8""",
                (material_id,),
            ).fetchall()

    def _save(self, rows, vectors):
        with self.search.db.connection() as db:
            db.executemany(
                "INSERT OR IGNORE INTO passage_vectors(passage_id,vector) VALUES (?,?)",
                [(r["id"], v.tobytes()) for r, v in zip(rows, vectors, strict=True)],
            )

    async def index_material(self, material_id):
        async with self.index_slot:
            try:
                runtime_checked = False
                retried = False
                while rows := await asyncio.to_thread(self._batch, material_id):
                    admission = (self.manager.admit("embedding", 60) if self.manager
                                 else self.inference_slot.use(3))
                    async with admission:
                        if self.runtime and not runtime_checked:
                            async with httpx.AsyncClient(base_url=BASE,trust_env=False) as client:
                                try:
                                    await self.runtime.ensure(client)
                                except RuntimeError:
                                    return  # Text search remains available if local startup is disabled.
                            runtime_checked = True
                        try:
                            vectors = await asyncio.to_thread(embeddings, [r["body"] for r in rows])
                        except (httpx.TransportError, httpx.HTTPStatusError) as exc:
                            if retried or (isinstance(exc,httpx.HTTPStatusError) and exc.response.status_code not in (429,500,502,503,504)):
                                raise
                            retried = True
                            runtime_checked = False
                            continue  # Re-enter the priority queue before retrying this batch.
                    await asyncio.to_thread(self._save, rows, vectors)
            except (httpx.HTTPError, TimeoutError):
                return  # Text search already covers every indexed passage.
