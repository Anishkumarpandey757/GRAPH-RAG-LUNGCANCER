# 🔄 HYBRID RAG SYSTEM - Excel Flow Implementation

## 📊 Excel Flow Mapping

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           USER QUESTION                                  │
│              "What are the symptoms of lung cancer?"                     │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
                    ┌────────────┴────────────┐
                    │  Intent & Entity        │
                    │  Extraction             │
                    │  • Intent: symptoms     │
                    │  • Entity: lung cancer  │
                    └────────────┬────────────┘
                                 │
                ┌────────────────┴────────────────┐
                │                                  │
        ┌───────▼────────┐              ┌────────▼────────┐
        │  GRAPH BASED   │              │  VECTOR BASED   │
        │  (Neo4j)       │              │  (ChromaDB)     │
        └───────┬────────┘              └────────┬────────┘
                │                                 │
        ┌───────▼────────┐              ┌────────▼────────┐
        │ Create Cypher  │              │ Generate Query  │
        │ Query          │              │ Embedding       │
        │ (Intent+Entity)│              │ (BGE-base)      │
        └───────┬────────┘              └────────┬────────┘
                │                                 │
        ┌───────▼────────┐              ┌────────▼────────┐
        │ Retrieve       │              │ Cosine          │
        │ Sections       │              │ Similarity      │
        │ + Calculate    │              │ Matching        │
        │ Weights/Paths  │              │                 │
        └───────┬────────┘              └────────┬────────┘
                │                                 │
        ┌───────▼────────┐              ┌────────▼────────┐
        │ Section +      │              │ Section +       │
        │ Graph Score    │              │ Vector Score    │
        └───────┬────────┘              └────────┬────────┘
                │                                 │
                └────────────────┬────────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │  NORMALIZE SCORES       │
                    │  (Min-Max 0-1 range)    │
                    │  • Graph scores → 0-1   │
                    │  • Vector scores → 0-1  │
                    └────────────┬────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │  UNIFIED SCORE          │
                    │  Formula:               │
                    │  (Graph + Vector) / 2   │
                    └────────────┬────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │  PICK TOP N SECTIONS    │
                    │  (N = 3)                │
                    │  Sorted by Unified Score│
                    └────────────┬────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │  GENERATION (Agent)     │
                    │  • Top N + User Query   │
                    │  • LLM: Qwen 2.5-1.5B   │
                    └────────────┬────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │  GENERATE ANSWER        │
                    └────────────┬────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │  VALIDATE ANSWER        │
                    │  (Remove duplicates)    │
                    └────────────┬────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │  FINAL ANSWER           │
                    └─────────────────────────┘
```

## 📋 Implementation Details

### 1️⃣ **Intent & Entity Extraction**
- **Function**: `extract_intent_and_entities(query)`
- **Input**: User question
- **Output**: 
  - Intent: "symptoms", "causes", "treatment", etc.
  - Entities: ["lung cancer", "symptoms", etc.]

### 2️⃣ **Graph-Based Retrieval** (Neo4j)
- **Function**: `Neo4jConnector.create_cypher_query_and_retrieve()`
- **Process**:
  1. Create Cypher query using intent + entities
  2. Calculate paths to relevant sections
  3. Assign weights based on:
     - Entity presence in text (1.0 per entity)
     - Intent matching (2.0)
     - Graph node matches (0.5)
- **Output**: `{section_name: {'text': '...', 'graph_score': 3.5}}`

### 3️⃣ **Vector-Based Retrieval** (ChromaDB)
- **Function**: `vector_based_retrieval(query, collection)`
- **Process**:
  1. Generate query embedding using BGE-base (built-in)
  2. Calculate cosine similarity with all sections
  3. Retrieve sections with distance scores
  4. Convert distance to similarity: `1.0 / (1.0 + distance)`
- **Output**: `{section_name: {'text': '...', 'vector_score': 0.85}}`

### 4️⃣ **Normalize Scores**
- **Function**: `normalize_and_unify_scores()`
- **Formula**: Min-Max Normalization
  ```
  normalized_score = (score - min) / (max - min)
  ```
- **Result**: All scores in 0-1 range

### 5️⃣ **Unified Score**
- **Formula**: 
  ```
  unified_score = (normalized_graph_score + normalized_vector_score) / 2
  ```
- **Purpose**: Combine both retrieval methods for balanced results

### 6️⃣ **Pick Top N**
- **Function**: `pick_top_n(sorted_results, n=3)`
- **Process**: Sort by unified_score DESC, take top N
- **Output**: List of top 3 sections with all scores

### 7️⃣ **Generate Answer**
- **Function**: `generate_answer(query, top_n_sections)`
- **Model**: Qwen 2.5-1.5B-Instruct
- **Context**: Top N sections concatenated
- **Parameters**:
  - max_new_tokens: 100
  - temperature: 0.3 (focused)
  - top_p: 0.85

### 8️⃣ **Validate Answer**
- **Process**: Remove duplicate sentences/lines
- **Output**: Clean, concise answer

## 🎯 Example Output

```
🔄 STEP 1: Intent & Entity Extraction
📌 Intent: symptoms
📌 Entities: ['lung cancer', 'symptoms']

🔄 STEP 2: Graph-Based Retrieval (Neo4j)
✅ Graph retrieval complete: 15 sections scored

🔄 STEP 3: Vector-Based Retrieval (ChromaDB + BGE)
✅ Vector retrieval complete: 10 sections scored

🔄 STEP 4: Normalizing & Unifying Scores
✅ Unified scoring complete: 15 total sections

🔄 STEP 5: Selecting Top 3 Sections
======================================================================
📊 TOP SECTIONS WITH UNIFIED SCORES
======================================================================

🏆 Rank 1: Clinical_Manifestation
   📈 Graph Score:   0.875
   📈 Vector Score:  0.923
   📈 Unified Score: 0.899

🏆 Rank 2: Introduction
   📈 Graph Score:   0.667
   📈 Vector Score:  0.812
   📈 Unified Score: 0.740

🏆 Rank 3: Abstract
   📈 Graph Score:   0.543
   📈 Vector Score:  0.701
   📈 Unified Score: 0.622

🔄 STEP 6: Generating Answer with LLM
🤖 Generating answer...

======================================================================
💡 ANSWER:
======================================================================
The symptoms of lung cancer include fatigue, weight loss, pain, 
coughing, fever, and lumps. These symptoms may indicate the presence 
of tumors in the lungs and should prompt immediate medical attention.
======================================================================
```

## 🚀 Usage

```python
# Run the hybrid system
python rag_hybrid_system.py

# Or import and use
from rag_hybrid_system import hybrid_rag_query

answer = hybrid_rag_query(
    question="What are the symptoms of lung cancer?",
    json_path="lung_cancer_fixed.json",
    top_n=3  # Number of top sections to use
)
```

## ✅ Advantages of Hybrid Approach

1. **Graph-Based** catches semantic relationships and entity connections
2. **Vector-Based** catches similar content and context
3. **Unified Score** balances both approaches
4. **Top N Selection** uses only most relevant context
5. **Faster** than using all retrieved content
6. **Better Quality** by combining two retrieval methods

## 🔧 Configuration

```python
# Adjust in hybrid_rag_query():
top_n = 3              # Number of sections to use (default: 3)
n_results = 10         # Vector retrieval count (default: 10)
max_new_tokens = 100   # LLM response length (default: 100)
temperature = 0.3      # Creativity (0.1-1.0, default: 0.3)
```
