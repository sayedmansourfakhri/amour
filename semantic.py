# semantic.py - AMOUR's "smart memory" with ChromaDB.
# SQLite finds research by exact number. ChromaDB finds research by MEANING,
# so "phone covers Karachi" can find an old report on "mobile cases Pakistan".
import chromadb

CHROMA_PATH = "chroma_db"
MAX_DISTANCE = 1.1   # smaller distance = more similar; above this we ignore it


def get_collection():
    client = chromadb.PersistentClient(path=CHROMA_PATH)
    return client.get_or_create_collection("research")   # uses Chroma's free local model


def remember(research_id, goal, report):
    get_collection().upsert(
        ids=[str(research_id)],
        documents=[goal],                      # we compare goals by meaning
        metadatas=[{"goal": goal, "research_id": research_id}],
    )
    remember_chunks(research_id, goal, report)


def get_chunks():
    client = chromadb.PersistentClient(path=CHROMA_PATH)
    return client.get_or_create_collection("chunks")


def remember_chunks(research_id, goal, report):
    """Cut a report into paragraphs and store each one, so chat can find exact facts."""
    body = report.split("Sources:")[0]
    paragraphs = [p.strip() for p in body.split("\n") if len(p.strip()) > 40]
    if not paragraphs:
        return
    get_chunks().upsert(
        ids=[f"{research_id}-{i}" for i in range(len(paragraphs))],
        documents=paragraphs,
        metadatas=[{"goal": goal, "research_id": research_id} for _ in paragraphs],
    )


def search_chunks(question, how_many=5):
    chunks = get_chunks()
    if chunks.count() == 0:
        return []
    results = chunks.query(query_texts=[question], n_results=min(how_many, chunks.count()))
    return [(doc, meta["goal"]) for doc, meta in zip(results["documents"][0], results["metadatas"][0])]


def past_knowledge(goal, how_many=3):
    """Short notes from earlier reports on similar goals, for the planner to build on."""
    related = find_related(goal)
    if not related:
        return ""
    ids = [rid for rid, _, _ in related]
    chunks = get_chunks()
    if chunks.count() == 0:
        return ""
    results = chunks.query(query_texts=[goal], n_results=min(how_many, chunks.count()),
                           where={"research_id": {"$in": ids}})
    return "\n".join(f"- (from '{meta['goal']}') {doc[:300]}"
                     for doc, meta in zip(results["documents"][0], results["metadatas"][0]))


def find_related(goal, how_many=3):
    collection = get_collection()
    if collection.count() == 0:
        return []
    results = collection.query(query_texts=[goal], n_results=min(how_many, collection.count()))
    related = []
    for meta, distance in zip(results["metadatas"][0], results["distances"][0]):
        if distance <= MAX_DISTANCE:
            related.append((meta["research_id"], meta["goal"], round(distance, 2)))
    return related


if __name__ == "__main__":
    # One-time: copy all old research from SQLite into ChromaDB
    import sqlite3
    from memory import DB_FILE
    conn = sqlite3.connect(DB_FILE)
    rows = conn.execute("SELECT id, goal, report FROM research WHERE goal != ''").fetchall()
    conn.close()
    for rid, goal, report in rows:
        remember(rid, goal, report)
    print(f"Added {len(rows)} past reports (and their paragraphs) to AMOUR's smart memory.")
