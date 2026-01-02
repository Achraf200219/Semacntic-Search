from flask import Flask, request, jsonify
import faiss
from sentence_transformers import SentenceTransformer
import sqlite3
import os
import numpy as np
from sklearn.decomposition import PCA

# Get the directory where app.py is located
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

index = faiss.read_index(os.path.join(BASE_DIR, "indexes.faiss"))
k = 5 
model = SentenceTransformer("all-MiniLM-L6-v2")

# Pre-compute PCA for 2D visualization (fitted on index vectors)
pca_2d = None
index_vectors_2d = None

def init_pca():
    """Initialize PCA with index vectors for 2D visualization"""
    global pca_2d, index_vectors_2d
    # Reconstruct vectors from FAISS index
    n_vectors = index.ntotal
    vectors = np.zeros((n_vectors, index.d), dtype='float32')
    for i in range(n_vectors):
        vectors[i] = index.reconstruct(i)
    
    pca_2d = PCA(n_components=2)
    index_vectors_2d = pca_2d.fit_transform(vectors)

init_pca()


app = Flask(__name__)


@app.route("/")
def home():
    return jsonify(
        {"message": "FAISS API ready", "index_size": index.ntotal, "dimension": index.d}
    )


@app.route("/search", methods=["GET", "POST"])
def search_indexes():
    try:
        q = request.args.get("q")

        if not q:
            return jsonify({"error": "Paramètre 'q' requis"}), 400

        embedding = model.encode(q)
        embedding = embedding.astype("float32")  
        embedding_2d = embedding.reshape(1, -1) 
        faiss.normalize_L2(embedding_2d) 

        distances, indices = index.search(embedding_2d, k) 

        results = []

        con = sqlite3.connect(os.path.join(BASE_DIR, "docs.db"))
        db = con.cursor()

        for i, doc_id in enumerate(indices[0]):
            id = int(doc_id)
            doc = db.execute(
                "SELECT id, title, content FROM docs WHERE id = ?", [id]
            ).fetchone()

            if doc:
                results.append(
                    {
                        "id": doc[0],
                        "title": doc[1],
                        "content": doc[2],
                        "score": float(distances[0][i]),
                    }
                )
        con.close()
        return jsonify(results)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/keyword-search", methods=["GET"])
def keyword_search():
    """Classic keyword-based search (exact string matching)"""
    try:
        q = request.args.get("q")
        if not q:
            return jsonify({"error": "Paramètre 'q' requis"}), 400

        con = sqlite3.connect(os.path.join(BASE_DIR, "docs.db"))
        db = con.cursor()
        
        # Search for exact keyword matches (case-insensitive)
        search_terms = q.lower().split()
        results = []
        
        # Get all documents
        docs = db.execute("SELECT id, title, content FROM docs").fetchall()
        
        for doc in docs:
            doc_id, title, content = doc
            content_lower = content.lower()
            title_lower = title.lower()
            
            # Count how many search terms appear in the document
            matches = sum(1 for term in search_terms if term in content_lower or term in title_lower)
            
            if matches > 0:
                # Calculate a simple relevance score based on term frequency
                total_occurrences = sum(
                    content_lower.count(term) + title_lower.count(term) 
                    for term in search_terms
                )
                results.append({
                    "id": doc_id,
                    "title": title,
                    "content": content,
                    "score": total_occurrences,
                    "matches": matches,
                    "total_terms": len(search_terms)
                })
        
        # Sort by number of matches, then by occurrences
        results.sort(key=lambda x: (x["matches"], x["score"]), reverse=True)
        con.close()
        
        return jsonify(results[:k])

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/compare-search", methods=["GET"])
def compare_search():
    """Return both semantic and keyword search results for comparison"""
    try:
        q = request.args.get("q")
        if not q:
            return jsonify({"error": "Paramètre 'q' requis"}), 400

        # Semantic search
        embedding = model.encode(q)
        embedding = embedding.astype("float32")
        embedding_2d = embedding.reshape(1, -1)
        faiss.normalize_L2(embedding_2d)
        distances, indices = index.search(embedding_2d, k)

        semantic_results = []
        con = sqlite3.connect(os.path.join(BASE_DIR, "docs.db"))
        db = con.cursor()

        for i, doc_id in enumerate(indices[0]):
            id = int(doc_id)
            doc = db.execute(
                "SELECT id, title, content FROM docs WHERE id = ?", [id]
            ).fetchone()
            if doc:
                semantic_results.append({
                    "id": doc[0],
                    "title": doc[1],
                    "content": doc[2],
                    "score": float(distances[0][i]),
                })

        # Keyword search
        search_terms = q.lower().split()
        keyword_results = []
        docs = db.execute("SELECT id, title, content FROM docs").fetchall()

        for doc in docs:
            doc_id, title, content = doc
            content_lower = content.lower()
            title_lower = title.lower()
            matches = sum(1 for term in search_terms if term in content_lower or term in title_lower)
            
            if matches > 0:
                total_occurrences = sum(
                    content_lower.count(term) + title_lower.count(term)
                    for term in search_terms
                )
                keyword_results.append({
                    "id": doc_id,
                    "title": title,
                    "content": content,
                    "score": total_occurrences,
                    "matches": matches
                })

        keyword_results.sort(key=lambda x: (x["matches"], x["score"]), reverse=True)
        con.close()

        return jsonify({
            "semantic": semantic_results,
            "keyword": keyword_results[:k],
            "query": q
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/visualize", methods=["GET"])
def visualize_vectors():
    """Get 2D projections of document vectors and optional query vector"""
    try:
        q = request.args.get("q")
        limit = int(request.args.get("limit", 50))
        
        con = sqlite3.connect(os.path.join(BASE_DIR, "docs.db"))
        db = con.cursor()
        
        # Get document info
        docs = db.execute("SELECT id, title FROM docs LIMIT ?", [limit]).fetchall()
        con.close()
        
        # Prepare response with 2D coordinates
        points = []
        for doc in docs:
            doc_id = doc[0]
            if doc_id < len(index_vectors_2d):
                points.append({
                    "id": doc_id,
                    "title": doc[1][:30] + "..." if len(doc[1]) > 30 else doc[1],
                    "x": float(index_vectors_2d[doc_id][0]),
                    "y": float(index_vectors_2d[doc_id][1]),
                    "type": "document"
                })
        
        query_point = None
        similar_ids = []
        
        if q:
            # Encode query and project to 2D
            embedding = model.encode(q)
            embedding = embedding.astype("float32").reshape(1, -1)
            faiss.normalize_L2(embedding)
            
            # Get similar documents
            distances, indices = index.search(embedding, k)
            similar_ids = [int(idx) for idx in indices[0]]
            
            # Project query to 2D space
            query_2d = pca_2d.transform(embedding)
            query_point = {
                "x": float(query_2d[0][0]),
                "y": float(query_2d[0][1]),
                "query": q,
                "type": "query"
            }
        
        return jsonify({
            "points": points,
            "query_point": query_point,
            "similar_ids": similar_ids
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/encode-words", methods=["POST"])
def encode_words():
    """Encode multiple words/phrases and return their 2D projections"""
    try:
        data = request.get_json()
        words = data.get("words", [])
        
        if not words:
            return jsonify({"error": "Liste de mots requise"}), 400
        
        # Encode all words
        embeddings = model.encode(words)
        embeddings = embeddings.astype("float32")
        faiss.normalize_L2(embeddings)
        
        # Project to 2D
        projections = pca_2d.transform(embeddings)
        
        results = []
        for i, word in enumerate(words):
            results.append({
                "word": word,
                "x": float(projections[i][0]),
                "y": float(projections[i][1])
            })
        
        return jsonify(results)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
