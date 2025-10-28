# Mathematical Formulas Used in Hybrid RAG System

This document explains all mathematical formulas used in the hybrid retrieval-augmented generation (RAG) system.

---

## 1. Min-Max Normalization

**Formula:**
```
x' = (x - x_min) / (x_max - x_min)
```

**Purpose:** Scale all scores to [0, 1] range for fair comparison

**Variables:**
- `x` = original score (raw score from graph or vector retrieval)
- `x_min` = minimum score in the dataset
- `x_max` = maximum score in the dataset
- `x'` = normalized score (result, between 0 and 1)

**Example:**
Given raw scores: [2.0, 3.5, 5.0]
- x_min = 2.0
- x_max = 5.0

Normalization:
- score 2.0 → (2.0 - 2.0) / (5.0 - 2.0) = 0.0 / 3.0 = **0.0**
- score 3.5 → (3.5 - 2.0) / (5.0 - 2.0) = 1.5 / 3.0 = **0.5**
- score 5.0 → (5.0 - 2.0) / (5.0 - 2.0) = 3.0 / 3.0 = **1.0**

**Implementation:**
```python
def normalize(val, vmin, vmax):
    if vmax - vmin == 0:
        return 0.0  # All values are same
    return (val - vmin) / (vmax - vmin)
```

---

## 2. Cosine Similarity (Vector-Based Retrieval)

**Formula:**
```
cos(θ) = (A · B) / (||A|| × ||B||)
```

**Purpose:** Measure similarity between query and document embeddings

**Variables:**
- `A` = query embedding vector (e.g., [0.2, 0.5, 0.8, ...])
- `B` = document embedding vector (e.g., [0.3, 0.4, 0.7, ...])
- `A · B` = dot product = Σ(a_i × b_i) = a₁b₁ + a₂b₂ + ... + aₙbₙ
- `||A||` = magnitude of A = √(Σ a_i²) = √(a₁² + a₂² + ... + aₙ²)
- `||B||` = magnitude of B = √(Σ b_i²) = √(b₁² + b₂² + ... + bₙ²)
- `θ` = angle between vectors
- `cos(θ)` = cosine similarity (range: -1 to 1, typically 0 to 1 for text)

**Example:**
```
Query vector A = [1, 2, 3]
Document vector B = [2, 3, 4]

Dot product: A · B = (1×2) + (2×3) + (3×4) = 2 + 6 + 12 = 20
Magnitude A: ||A|| = √(1² + 2² + 3²) = √14 ≈ 3.742
Magnitude B: ||B|| = √(2² + 3² + 4²) = √29 ≈ 5.385

Cosine Similarity = 20 / (3.742 × 5.385) = 20 / 20.15 ≈ 0.993 (very similar!)
```

**ChromaDB Implementation:**
ChromaDB returns L2 (Euclidean) distance. We convert to similarity:
```python
similarity_score = 1.0 / (1.0 + distance)
```

This mapping:
- distance = 0 → similarity = 1.0 (identical)
- distance = 1 → similarity = 0.5
- distance = ∞ → similarity → 0 (completely different)

---

## 3. Graph Path Scoring (Graph-Based Retrieval)

**Formula:**
```
score = Σ (path_weight / path_length)
```

**Purpose:** Calculate relevance based on graph relationships

**Scoring Rules:**

### Path Type 1: Intent → Section (Direct Match)
- **Path Length:** 1
- **Weight:** +2.0 points
- **When:** Section name matches intent keywords
- **Example:** Intent="symptoms", Section="Introduction" (contains symptom info)

### Path Type 2: Intent → Entity → Section
- **Path Length:** 2
- **Weight:** +0.5 per entity found
- **When:** Entity mentioned in section text
- **Example:** Entity="lung cancer" found in section text

### Path Type 3: Section Title Relevance
- **Path Length:** 1
- **Weight:** +1.0 points
- **When:** Section title contains entity keywords
- **Example:** Entity="machine learning", Section="Methodology" (ML methods discussed)

### Path Type 4: Multiple Entity Occurrences
- **Weight:** +0.1 per additional occurrence (capped at +0.5)
- **When:** Entity appears multiple times in section

**Complete Example:**
```
Query: "What are the symptoms of lung cancer?"
Intent: symptoms
Entities: ["lung cancer", "symptoms"]

Section: "Introduction"
- Intent match (Introduction contains symptom info): +2.0
- "lung cancer" found 3 times: +0.5 + (2 × 0.1) = +0.7
- "symptoms" in section title: +1.0
- Total Graph Score: 3.7
```

**Cypher Query Equivalent:**
```cypher
MATCH (i:Intent {name: $intent})-[r*1..3]-(s:Section)
WHERE any(e IN $entities WHERE (e)-[:MENTIONED_IN]->(s))
RETURN s, length(r) as path_length, count(*) as relevance
ORDER BY relevance DESC, path_length ASC
```

---

## 4. Unified Score Calculation

**Formula:**
```
unified_score = (normalized_graph_score + normalized_vector_score) / 2
```

**Purpose:** Combine both retrieval methods equally

**Variables:**
- `normalized_graph_score` = graph score after min-max normalization [0, 1]
- `normalized_vector_score` = vector score after min-max normalization [0, 1]
- `unified_score` = final combined score [0, 1]

**Example:**
```
Section: "Introduction"
Raw Graph Score: 3.5
Raw Vector Score: 0.450

After normalization (assume min=0, max=5.5 for graph; min=0, max=0.550 for vector):
Normalized Graph = (3.5 - 0) / (5.5 - 0) = 0.636
Normalized Vector = (0.450 - 0) / (0.550 - 0) = 0.818

Unified Score = (0.636 + 0.818) / 2 = 0.727
```

**Weighting Variants:**
Current implementation uses equal weights (0.5 + 0.5). Can be adjusted:
```python
# Equal weights (current)
unified = 0.5 * norm_graph + 0.5 * norm_vector

# Favor graph more
unified = 0.7 * norm_graph + 0.3 * norm_vector

# Favor vector more
unified = 0.3 * norm_graph + 0.7 * norm_vector
```

---

## 5. Complete Pipeline Flow

```
1. User Query: "What are the symptoms of lung cancer?"
   ↓
2. Extract Intent + Entities
   Intent: symptoms
   Entities: ["lung cancer", "symptoms"]
   ↓
3a. Graph-Based Retrieval          3b. Vector-Based Retrieval
    ↓                                   ↓
    Cypher Query Paths                  Cosine Similarity
    ↓                                   ↓
    Section Scores                      Section Scores
    (raw: 0-5 range)                    (raw: 0-1 range)
    ↓                                   ↓
4. Min-Max Normalization (both to [0,1])
   ↓
5. Unified Score = (Graph + Vector) / 2
   ↓
6. Sort by Unified Score (descending)
   ↓
7. Pick Top N sections
   ↓
8. Generate Answer using LLM
```

---

## 6. Complexity Analysis

### Time Complexity:
- **Intent/Entity Extraction:** O(n) where n = query length
- **Graph Scoring:** O(m × k) where m = number of sections, k = number of entities
- **Vector Similarity:** O(m × d) where m = number of sections, d = embedding dimension
- **Normalization:** O(m) where m = number of sections
- **Total:** O(m × (k + d))

### Space Complexity:
- **Graph Scores:** O(m) where m = number of sections
- **Vector Scores:** O(m)
- **Embeddings:** O(m × d) where d = embedding dimension (typically 768 or 1024)
- **Total:** O(m × d)

---

## 7. Validation Examples

### Test Case 1: Perfect Match
```
Query: "symptoms of lung cancer"
Section: "Introduction" contains: "symptoms of lung cancer include fatigue, cough..."

Expected:
- Graph Score: High (2.5+) - direct intent match + entities
- Vector Score: High (0.9+) - high cosine similarity
- Unified Score: High (0.85+)
- Rank: 1
```

### Test Case 2: Partial Match
```
Query: "deep learning methodology"
Section: "Methodology" contains: "We used CNN for classification..."

Expected:
- Graph Score: Medium (1.5-2.0) - intent match, no exact entity
- Vector Score: Medium (0.6-0.8) - partial semantic match
- Unified Score: Medium (0.5-0.7)
- Rank: 2-3
```

### Test Case 3: No Match
```
Query: "symptoms"
Section: "References" contains: "List of citations..."

Expected:
- Graph Score: Low (0-0.5)
- Vector Score: Low (0-0.3)
- Unified Score: Low (0-0.2)
- Rank: 10+
```

---

## References

1. **Min-Max Normalization**: Han, J., Kamber, M., & Pei, J. (2011). Data Mining: Concepts and Techniques (3rd ed.)
2. **Cosine Similarity**: Salton, G., & McGill, M. J. (1983). Introduction to Modern Information Retrieval
3. **Graph-Based Ranking**: Page, L., et al. (1999). The PageRank Citation Ranking
4. **RAG Systems**: Lewis, P., et al. (2020). Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks

---

**Last Updated:** October 18, 2025
**System Version:** Hybrid RAG v2.0
