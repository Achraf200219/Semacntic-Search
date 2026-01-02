# Bases Vectorielles & Recherche Sémantique

Moteur de recherche sémantique qui comprend le **sens** des requêtes plutôt que de faire une simple correspondance de mots-clés. Chercher "voiture rapide" trouvera aussi "automobile sportive" ou "véhicule performant".

**Technologies** : Flask + FAISS + Sentence Transformers + Vue.js 

---

## Installation rapide

```bash
# Backend
cd backend
python dataset.py
python indexer.py
python app.py

# Frontend (nouveau terminal)
cd frontend
npm install
npm run dev
```

Accès : Frontend → `http://localhost:5173` | API → `http://localhost:5000`

---

## Comment ça marche ?

### Le principe
Au lieu de comparer des mots, on compare des **vecteurs mathématiques** qui capturent le sens du texte.

```
"machine learning"          →  [0.2, 0.8, 0.1, ..., 0.5]  (384 dimensions)
"apprentissage automatique" →  [0.21, 0.79, 0.11, ..., 0.49]

Similarité cosinus élevée = textes similaires !
```

### Architecture en 3 étapes

**1. Préparation (`dataset.py`)**
- Charge les documents sources
- Crée une base SQLite avec les métadonnées

**2. Indexation (`indexer.py`)**
```python
model = SentenceTransformer("all-MiniLM-L6-v2")
embeddings = model.encode(documents)  # Texte → Vecteurs
index = faiss.IndexFlatIP(384)        # Index FAISS
index.add(embeddings)                 # Ajoute les vecteurs
```

**3. Recherche (`app.py`)**
```python
query_vector = model.encode("deep learning")
similarities, indices = index.search(query_vector, k=5)
# Retourne les 5 documents les plus similaires
```

---

## Avantages

**Comprend les synonymes** : "automobile" trouve "voiture", "véhicule"  
**Comprend le contexte** : "apple fruit" vs "Apple entreprise"  
**Multilingue** : trouve "apprentissage automatique" pour "machine learning"  
**Rapide** : 10k docs en ~5-10ms, 1M docs en ~50-100ms

---

## FAISS : IndexFlatIP

Utilise le **produit scalaire** (équivalent à similarité cosinus avec vecteurs normalisés).

**Pourquoi IndexFlatIP ?**
- Vecteurs normalisés par Sentence Transformers
- Score intuitif (0-1, plus élevé = meilleur)
- Précision maximale pour <100k documents

| Index | Vitesse | Précision | RAM | Usage |
|-------|---------|-----------|-----|-------|
| **FlatIP** | Lent | 100% | Élevée | <100k docs |
| **IVFFlat** | Rapide | 90-95% | Moyenne | 100k-10M |
| **HNSW** | Très rapide | 95-99% | Élevée | Meilleure qualité |

---

## API

**`GET /`** - Infos sur l'index
```json
{"message": "FAISS API ready", "index_size": 1000, "dimension": 384}
```

**`GET /search?q=requête`** - Recherche
```json
[
  {"id": 42, "title": "Introduction to ML", "snippet": "...", "score": 0.89},
  {"id": 15, "title": "Deep Learning Guide", "snippet": "...", "score": 0.82}
]
```

---

## Ressources

- [FAISS](https://faiss.ai/) - Recherche vectorielle
- [Sentence Transformers](https://www.sbert.net/) - Modèles d'embeddings
- [Hugging Face Models](https://huggingface.co/models?library=sentence-transformers)

---

**Le principe en une phrase :** Transformer du texte en vecteurs, calculer leur similarité cosinus pour trouver ce qui est sémantiquement proche. 