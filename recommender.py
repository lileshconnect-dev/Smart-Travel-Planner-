# recommender.py
"""
Simple content-based recommender using TF-IDF over vibe_tags + description.
Requires scikit-learn (TfidfVectorizer, cosine_similarity).
"""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import db as dbmod

def _build_docs():
    """
    Returns two lists:
    - ids: list of destination IDs
    - docs: list of combined text (vibe_tags + description) in the same order
    """
    rows = dbmod.search_destinations()  # all rows
    ids = []
    docs = []
    for r in rows:
        ids.append(r["id"])
        text = " ".join([
            (r["vibe_tags"] or ""),
            (r["description"] or ""),
            r["name"] if r["name"] else ""
        ])
        docs.append(text)
    return ids, docs

def recommend_destinations(user_query, top_n=5):
    """
    user_query: string of keywords (e.g., "beach relax food")
    returns: list of tuples (name, country, score, description)
    """
    if not user_query or not user_query.strip():
        return []

    ids, docs = _build_docs()
    if not docs:
        return []

    vectorizer = TfidfVectorizer(stop_words="english")
    # fit on docs and transform query
    tfidf = vectorizer.fit_transform(docs + [user_query])
    query_vec = tfidf[-1]
    doc_vecs = tfidf[:-1]
    sims = cosine_similarity(query_vec, doc_vecs).flatten()

    scored = sorted(zip(ids, sims), key=lambda x: x[1], reverse=True)
    results = []
    # map id -> row for quick lookup
    rows = {r["id"]: r for r in dbmod.search_destinations()}
    for did, score in scored[:top_n]:
        r = rows.get(did)
        if r:
            results.append((r["name"], r["country"], float(score), r["description"]))
    return results

# quick test when run directly
if __name__ == "__main__":
    q = "beach relax"
    recs = recommend_destinations(q, top_n=5)
    for name, country, score, desc in recs:
        print(f"{name} ({country}) - {score:.2f}")
