"""Verify saved classroom vectors and source isolation in a fresh process on the test database."""

import json
import sys
from pathlib import Path

import numpy as np

from app.core.resources import PrioritySlot
from app.retrieval.desktop import DesktopRetrieval
from storage.database import Database
from storage.learning_profile import LearningProfileStore
from storage.passage_search import PassageSearch


def check(path):
    db = Database(path)
    with db.connection() as conn:
        material, = conn.execute("SELECT id FROM uploaded_materials").fetchone()
        rows = conn.execute("""SELECT p.page, v.vector FROM passage_locations p
            LEFT JOIN passage_vectors v ON v.passage_id=p.id
            WHERE p.material_id=? AND p.length>0 ORDER BY p.page""", (material,)).fetchall()
    vectors = [np.frombuffer(row["vector"], dtype="float32") for row in rows if row["vector"]]
    store = LearningProfileStore(db)
    store.add_material("Unrelated decoy", "fixture", "notes", "A weighted sum equals 9999 here.", [], [])
    search = PassageSearch(db)
    lexical = search.find("weighted sum", material_id=material, ranked=True)
    hybrid = DesktopRetrieval(search, PrioritySlot()).context("weighted sum", material)
    result = dict(expected=len(rows), saved=len(vectors), pages=[r["page"] for r in rows],
                  dimensions=[v.size for v in vectors], finite=all(np.isfinite(v).all() for v in vectors),
                  lexical=lexical, hybrid=hybrid)
    print(json.dumps(result))
    assert result["pages"] == [1, 2, 3] and result["saved"] == result["expected"]
    assert result["finite"] and all(v.size == 1024 and np.linalg.norm(v) > 0 for v in vectors)
    for answer in (lexical, hybrid):
        assert "page 2" in answer and "weighted sum is 7" in answer and "9999" not in answer


if __name__ == "__main__":
    check(Path(sys.argv[1]))
