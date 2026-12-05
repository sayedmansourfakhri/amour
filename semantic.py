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
    print(f"Added {len(rows)} past reports to AMOUR's smart memory.")
