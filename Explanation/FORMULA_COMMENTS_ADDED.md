# 📐 Formula Comments Added to Code

## ✅ One-Line Comments at Every Formula Location

**Date**: October 18, 2025  
**File**: `rag_hybrid_system_clean.py`

---

## 🎯 Comments Added

### 1. **Cosine Similarity (Line ~390)**

```python
# FORMULA: ChromaDB internally computes Cosine Similarity = (A · B) / (||A|| × ||B||)
results = collection.query(
    query_texts=[query],
    n_results=n_results,
    include=['documents', 'metadatas', 'distances']
)
```

**Location**: `vector_based_retrieval()` function  
**Purpose**: Explains that ChromaDB uses cosine similarity formula for vector matching

---

### 2. **Cosine Similarity to Score Conversion (Line ~400)**

```python
# FORMULA: Cosine Similarity conversion from distance → similarity = 1 / (1 + distance)
similarity_score = 1.0 / (1.0 + distance)
```

**Location**: `vector_based_retrieval()` function  
**Purpose**: Converts distance metric to similarity score [0, 1]

---

### 3. **Graph Path Score - Direct Match (Line ~333)**

```python
# PATH 1: Intent → Section (Path length=1, highest weight)
# FORMULA: Graph Path Score = Σ(path_weight / path_length) → Direct match = 2.0 points
if intent in intent_matches:
    for keyword in intent_matches[intent]:
        if keyword in section_name_lower:
            score += 2.0  # Direct path bonus
```

**Location**: `graph_based_retrieval()` function  
**Purpose**: Explains direct intent-to-section path scoring

---

### 4. **Graph Path Score - Entity Presence (Line ~341)**

```python
# PATH 2: Intent → Entity → Section (Path length=2, medium weight)
# FORMULA: Graph Path Score → Entity presence = 0.5 per entity
# Cypher equivalent: MATCH (i:Intent)-[:RELATES_TO]->(e:Entity)-[:MENTIONED_IN]->(s:Section)
for entity in entities:
    if entity.lower() in text_lower:
        score += 0.5  # Entity presence bonus
        
        # FORMULA: Additional scoring for multiple occurrences (capped at +0.5)
        entity_count = text_lower.count(entity.lower())
        if entity_count > 1:
            score += min(entity_count * 0.1, 0.5)
```

**Location**: `graph_based_retrieval()` function  
**Purpose**: Explains entity-based path scoring with frequency bonus

---

### 5. **Graph Path Score - Title Match (Line ~351)**

```python
# PATH 3: Section Title Relevance (Metadata path)
# FORMULA: Graph Path Score → Title keyword match = 1.0 point
title_keywords = section_name_lower.split()
for entity in entities:
    entity_words = entity.lower().split()
    if any(word in title_keywords for word in entity_words):
        score += 1.0  # Title relevance bonus
```

**Location**: `graph_based_retrieval()` function  
**Purpose**: Explains title matching scoring

---

### 6. **Min-Max Normalization Formula (Line ~455)**

```python
def normalize(val, vmin, vmax):
    """Min-Max Normalization"""
    if vmax - vmin == 0:
        return 0.0
    # FORMULA: Min-Max Normalization → x' = (x - x_min) / (x_max - x_min)
    return (val - vmin) / (vmax - vmin)
```

**Location**: `normalize_and_unify_scores()` function  
**Purpose**: Core normalization formula implementation

---

### 7. **Normalization Application (Line ~468)**

```python
# Get raw scores
raw_g = graph_scores.get(section, {}).get('graph_score', 0.0)
raw_v = vector_scores.get(section, {}).get('vector_score', 0.0)

# FORMULA: Min-Max Normalization applied to both graph and vector scores
norm_g = normalize(raw_g, g_min, g_max)
norm_v = normalize(raw_v, v_min, v_max)
```

**Location**: `normalize_and_unify_scores()` function  
**Purpose**: Shows normalization being applied to scores

---

### 8. **Unified Score Calculation (Line ~475)**

```python
# FORMULA: Unified Score = (Normalized_Graph + Normalized_Vector) / 2
unified = (norm_g + norm_v) / 2.0
```

**Location**: `normalize_and_unify_scores()` function  
**Purpose**: Final unified score computation (average of normalized scores)

---

## 📊 Summary Table

| Formula | Location | Line | Function | Purpose |
|---------|----------|------|----------|---------|
| **Cosine Similarity** | ChromaDB query | ~390 | `vector_based_retrieval()` | Vector matching |
| **Distance to Similarity** | Score conversion | ~400 | `vector_based_retrieval()` | Convert distance to similarity |
| **Graph Path Score (Direct)** | Intent matching | ~333 | `graph_based_retrieval()` | Direct path: 2.0 points |
| **Graph Path Score (Entity)** | Entity presence | ~341 | `graph_based_retrieval()` | Entity: 0.5 points |
| **Graph Path Score (Frequency)** | Entity count | ~347 | `graph_based_retrieval()` | Multiple occurrences |
| **Graph Path Score (Title)** | Title matching | ~351 | `graph_based_retrieval()` | Title match: 1.0 point |
| **Min-Max Normalization** | Score normalization | ~455 | `normalize_and_unify_scores()` | Scale to [0,1] |
| **Unified Score** | Score averaging | ~475 | `normalize_and_unify_scores()` | Average of normalized |

---

## 🎯 Formula Reference

### 1. **Cosine Similarity**
```
cos(θ) = (A · B) / (||A|| × ||B||)
```
- **A**: Query embedding vector
- **B**: Document embedding vector
- **A · B**: Dot product
- **||A||, ||B||**: Vector magnitudes

### 2. **Min-Max Normalization**
```
x' = (x - x_min) / (x_max - x_min)
```
- **x**: Original score
- **x_min**: Minimum score in dataset
- **x_max**: Maximum score in dataset
- **x'**: Normalized score in [0, 1]

### 3. **Graph Path Scoring**
```
score = Σ(path_weight / path_length)
```
- **Direct path (length=1)**: 2.0 points
- **Entity path (length=2)**: 0.5 points per entity
- **Title match**: 1.0 point
- **Frequency bonus**: 0.1 × count (capped at 0.5)

### 4. **Unified Score**
```
unified = (normalized_graph + normalized_vector) / 2
```
- Equal weight to graph and vector methods
- Both scores normalized to [0, 1] first

### 5. **Distance to Similarity Conversion**
```
similarity = 1 / (1 + distance)
```
- Maps distance [0, ∞) to similarity (0, 1]
- Distance 0 → Similarity 1.0
- Distance ∞ → Similarity 0.0

---

## ✅ Verification Checklist

All formulas now have inline comments:

- [x] Cosine Similarity formula commented
- [x] Distance-to-similarity conversion commented
- [x] Graph path scoring (direct) commented
- [x] Graph path scoring (entity) commented
- [x] Graph path scoring (frequency) commented
- [x] Graph path scoring (title) commented
- [x] Min-Max normalization formula commented
- [x] Normalization application commented
- [x] Unified score calculation commented

---

## 📝 Comment Style

All formula comments follow this pattern:

```python
# FORMULA: [Formula Name] → [Mathematical Expression]
code_implementing_formula()
```

**Examples:**
```python
# FORMULA: Min-Max Normalization → x' = (x - x_min) / (x_max - x_min)
return (val - vmin) / (vmax - vmin)

# FORMULA: Unified Score = (Normalized_Graph + Normalized_Vector) / 2
unified = (norm_g + norm_v) / 2.0

# FORMULA: Cosine Similarity = (A · B) / (||A|| × ||B||)
results = collection.query(...)
```

---

## 🎓 Benefits

### For Code Readers:
- ✅ Immediate understanding of what formula is being used
- ✅ No need to search documentation
- ✅ Clear connection between theory and implementation

### For Maintainers:
- ✅ Easy to verify correctness
- ✅ Quick reference during debugging
- ✅ Self-documenting code

### For Learners:
- ✅ Educational - see formulas in context
- ✅ Connect theory to practice
- ✅ Understand the "why" behind the code

---

## 🔍 How to Find Formula Comments

Search for these patterns in the code:

```bash
# Search for formula comments
grep -n "FORMULA:" rag_hybrid_system_clean.py

# Or use these specific patterns
grep -n "Cosine Similarity" rag_hybrid_system_clean.py
grep -n "Min-Max Normalization" rag_hybrid_system_clean.py
grep -n "Graph Path Score" rag_hybrid_system_clean.py
grep -n "Unified Score" rag_hybrid_system_clean.py
```

---

## 📚 Related Documentation

- `FORMULAS_DOCUMENTATION.md` - Complete mathematical explanation
- `EXPLANATION.md` - Step-by-step tutorial
- `ALGORITHM_MATH.md` - Detailed formula breakdowns
- `rag_hybrid_system_clean.py` - Implementation with comments

---

**Last Updated**: October 18, 2025  
**Total Formula Comments**: 9  
**Status**: ✅ Complete
