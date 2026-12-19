import asyncio
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import AsyncMock, Mock

import httpx
import numpy as np

from app.core.resources import PrioritySlot
from app.retrieval.desktop import DesktopRetrieval
from storage.database import Database
from storage.learning_profile import LearningProfileStore
from storage.passage_search import PassageSearch, passages


def test_dense_index_after_runtime_recovery(tmp_path, monkeypatch):
    db=Database(tmp_path/"study.db")
    store=LearningProfileStore(db)
    material=store.add_material("Density","lesson.md","notes","Mass divided by volume.",[],[])
    search=PassageSearch(db)
    search.find("volume")
    runtime=Mock()
    runtime.ensure=AsyncMock(side_effect=[RuntimeError("offline"),None,None])
    index=DesktopRetrieval(search,PrioritySlot(),runtime)
    embed=Mock(side_effect=[httpx.ConnectError("transient"),np.ones((1,4),dtype="float32")])
    monkeypatch.setattr("app.retrieval.desktop.embeddings",embed)
    async def exercise():
        await index.index_material(material)
        embed.assert_not_called()
        assert "Density" in index.context("volume")
        await index.index_material(material)
        await index.index_material(material)
    asyncio.run(exercise())
    assert runtime.ensure.await_count==3
    assert embed.call_count==2
    with db.connection() as conn:
        assert conn.execute("SELECT count(*) FROM passage_vectors").fetchone()[0]==1


def test_search_old_uploads_and_new_uploads(tmp_path):
    db = Database(tmp_path / "study.db")
    store = LearningProfileStore(db)
    store.add_material("Biology", "b.pdf", "notes",
                       "--- Page 1 ---\n# Cells\nCells divide.\n--- Page 9 ---\n# Transport\nOsmosis moves water.", [], [])
    search = PassageSearch(db)
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(search.find, ["osmosis", "osmosis"]))
    assert results[0] == results[1]
    assert "Biology / Transport / page 9" in results[0]
    assert "Cells divide" not in results[0]
    new_id = store.add_material("Physics", "p.txt", "notes", "Momentum depends on mass and velocity.", [], [])
    assert "Physics" in search.find("What is momentum?")
    assert search.find("quasars") == ""
    assert "Physics" in search.find("lesson", material_id=new_id)
    assert search.find('" OR * : !!!') == ""
    with db.connection() as conn:
        assert conn.execute("SELECT count(*) FROM passage_locations").fetchone()[0] == 3


def test_passage_offsets_preserve_long_unicode_text():
    raw = "कककककक " * 530
    chunks = list(passages(raw))
    assert len(chunks) > 1
    assert "".join(raw[start:start+size] for _, _, start, size in chunks) == raw


def test_selected_document_scopes_lexical_and_dense_results(tmp_path, monkeypatch):
    db = Database(tmp_path / "study.db")
    store = LearningProfileStore(db)
    selected = store.add_material("Lesson", "a", "notes", "--- Page 2 ---\nWeight scales input.", [], [])
    other = store.add_material("Other", "b", "notes", "Weight belongs to an unrelated example.", [], [])
    retrieval = DesktopRetrieval(PassageSearch(db), PrioritySlot())
    assert "Lesson / page 2" in retrieval.context("weight", selected)
    assert retrieval.context("unrelated", selected) == ""
    monkeypatch.setattr("app.retrieval.desktop.embeddings", lambda texts: np.ones((len(texts), 4), dtype="float32"))
    monkeypatch.setattr("app.retrieval.documents.embeddings", lambda texts: np.ones((len(texts), 4), dtype="float32"))
    asyncio.run(retrieval.index_material(other))
    assert retrieval.context("unrelated", selected) == ""
    asyncio.run(retrieval.index_material(selected))
    result = retrieval.context("weight", selected)
    assert "Lesson / page 2" in result and "Other" not in result
