# Algorithm Flow & Mathematical Formulas

## 🔄 Complete Algorithm Flow

### **Main Algorithm: RAG Query Processing**

```python
FUNCTION rag_query_optimized(user_question):
    
    # ========================================
    # STEP 1: Entity Extraction
    # ========================================
    
    entities = extract_entities(user_question)
    # Input: "What is the most accurate algorithm?"
    # Output: ['accurate', 'algorithm', 'machine learning']
    
    # Algorithm:
    # For each word in question:
    #     If word in medical_terms OR word in ml_terms:
    #         Add to entities list
    
    
    # ========================================
    # STEP 2: Vector Embedding & Retrieval
    # ========================================
    
    query_embedding = embed(user_question)
    # Convert text to 768-dimensional vector
    # Formula: embedding = TransformerModel(tokenize(text))
    
    results = chromadb.query(
        query_embedding, 
        n_results=2,
        similarity_metric='cosine'
    )
    
    # For each document in database:
    #     similarity = cosine_similarity(query_embedding, doc_embedding)
    #     If similarity > threshold:
    #         Add to results
    
    # Sort by similarity (highest first)
    # Return top 2 documents
    
    
    # ========================================
    # STEP 3: Graph Database Query
    # ========================================
    
    graph_entities = []
    
    For each entity in entities:
        cypher_query = """
            MATCH (s:Section)-[:HAS_ENTITY]->(e:Entity)
            WHERE toLower(e.name) CONTAINS toLower($entity)
            RETURN e.name, e.type
            LIMIT 10
        """
        
        results = neo4j.execute(cypher_query, entity=entity)
        graph_entities.append(results)
    
    # Graph Traversal Algorithm:
    # 1. Start from entity nodes
    # 2. Follow relationships
    # 3. Collect connected nodes
    # 4. Return unique entities
    
    
    # ========================================
    # STEP 4: Graph to Text Conversion
    # ========================================
    
    graph_text = "Relevant entities: "
    For each entity in graph_entities:
        graph_text += f"{entity.name} ({entity.type}), "
    
    
    # ========================================
    # STEP 5: Prompt Construction
    # ========================================
    
    prompt = f"""
    Context from paper: {chromadb_results}
    Graph insights: {graph_text}
    Question: {user_question}
    Answer:
    """
    
    
    # ========================================
    # STEP 6: LLM Generation
    # ========================================
    
    # Tokenization
    tokens = tokenizer.encode(prompt)
    # "What is" → [Token_123, Token_456]
    
    # Forward pass through transformer
    For layer in range(num_layers):
        # Self-attention
        attention_scores = compute_attention(tokens)
        tokens = apply_attention(tokens, attention_scores)
        
        # Feed-forward
        tokens = feed_forward_network(tokens)
    
    # Generate tokens one by one
    generated_text = ""
    For i in range(max_tokens):
        # Predict next token
        next_token_probs = model.predict_next(tokens)
        
        # Sample from probability distribution
        next_token = sample(next_token_probs, temperature=0.7)
        
        generated_text += next_token
        tokens.append(next_token)
        
        If next_token == END_TOKEN:
            break
    
    
    # ========================================
    # STEP 7: Return Answer
    # ========================================
    
    return generated_text

END FUNCTION
```

---

## 📐 Mathematical Formulas Explained

### **1. Cosine Similarity**

**Purpose:** Measure how similar two vectors are

**Formula:**
```
                    A · B
cos(θ) = ─────────────────────
         ||A|| × ||B||

Where:
• A · B = Dot product = Σ(Aᵢ × Bᵢ)
• ||A|| = Magnitude of A = √(Σ Aᵢ²)
• ||B|| = Magnitude of B = √(Σ Bᵢ²)
```

**Step-by-Step Example:**
```
Vector A = [4, 2, 3]  (Query embedding)
Vector B = [3, 5, 1]  (Document embedding)

Step 1: Dot Product
A · B = (4×3) + (2×5) + (3×1)
      = 12 + 10 + 3
      = 25

Step 2: Magnitude of A
||A|| = √(4² + 2² + 3²)
      = √(16 + 4 + 9)
      = √29
      = 5.39

Step 3: Magnitude of B
||B|| = √(3² + 5² + 1²)
      = √(9 + 25 + 1)
      = √35
      = 5.92

Step 4: Cosine Similarity
cos(θ) = 25 / (5.39 × 5.92)
       = 25 / 31.91
       = 0.783

Result: 78.3% similar! ✅
```

**When to use:**
- Comparing query with documents
- Finding similar sentences
- Semantic search

---

### **2. Attention Mechanism**

**Purpose:** Let the model focus on important parts of the input

**Formula:**
```
Attention(Q, K, V) = softmax(QKᵀ / √dₖ) × V

Where:
• Q = Query matrix (what we're looking for)
• K = Key matrix (what's available)
• V = Value matrix (actual content)
• dₖ = dimension of key vectors (typically 64)
• √dₖ = scaling factor to prevent large values
```

**Step-by-Step Example:**

Given sentence: "Random Forest achieved 99.99% accuracy"

```
Step 1: Create Q, K, V matrices

Word           Q Vector     K Vector     V Vector
─────────────────────────────────────────────────
Random         [0.5, 0.8]   [0.6, 0.7]   [Content_1]
Forest         [0.7, 0.6]   [0.8, 0.5]   [Content_2]
achieved       [0.3, 0.4]   [0.2, 0.5]   [Content_3]
99.99%         [0.9, 0.2]   [0.9, 0.3]   [Content_4]
accuracy       [0.8, 0.7]   [0.7, 0.8]   [Content_5]


Step 2: Calculate QKᵀ (Query × Key transpose)

For "Random" attending to all words:

QKᵀ = Q_Random × [K_Random, K_Forest, K_achieved, K_99.99%, K_accuracy]ᵀ

Score_Random→Random = (0.5×0.6) + (0.8×0.7) = 0.86
Score_Random→Forest = (0.5×0.8) + (0.8×0.5) = 0.80
Score_Random→achieved = (0.5×0.2) + (0.8×0.5) = 0.50
Score_Random→99.99% = (0.5×0.9) + (0.8×0.3) = 0.69
Score_Random→accuracy = (0.5×0.7) + (0.8×0.8) = 0.99 ← Highest!


Step 3: Scale by √dₖ

dₖ = 2 (dimension size in our example)
√dₖ = √2 = 1.414

Scaled scores:
0.86/1.414 = 0.608
0.80/1.414 = 0.566
0.50/1.414 = 0.354
0.69/1.414 = 0.488
0.99/1.414 = 0.700


Step 4: Apply softmax (convert to probabilities)

e^0.608 = 1.837
e^0.566 = 1.761
e^0.354 = 1.425
e^0.488 = 1.629
e^0.700 = 2.014

Sum = 8.666

Attention weights:
Random:   1.837/8.666 = 0.212 (21.2%)
Forest:   1.761/8.666 = 0.203 (20.3%)
achieved: 1.425/8.666 = 0.164 (16.4%)
99.99%:   1.629/8.666 = 0.188 (18.8%)
accuracy: 2.014/8.666 = 0.232 (23.2%) ← Most attention!


Step 5: Weighted sum of values

Output = (0.212 × Content_1) + (0.203 × Content_2) + 
         (0.164 × Content_3) + (0.188 × Content_4) + 
         (0.232 × Content_5)

Result: "Random" pays most attention to "accuracy" (23.2%)!
```

**Intuition:**
When the model sees "Random", it automatically focuses on "accuracy" because they're strongly related in context!

---

### **3. Softmax Function**

**Purpose:** Convert arbitrary scores to probabilities (sum = 1)

**Formula:**
```
           e^xᵢ
softmax(xᵢ) = ─────
           Σⱼ e^xⱼ

Where:
• xᵢ = input score for position i
• e = Euler's number (≈2.718)
• Σⱼ = sum over all positions
```

**Step-by-Step Example:**
```
Input scores: [2.0, 1.0, 0.5, 3.0]

Step 1: Calculate e^x for each score
e^2.0 = 7.389
e^1.0 = 2.718
e^0.5 = 1.649
e^3.0 = 20.086

Step 2: Sum all values
Total = 7.389 + 2.718 + 1.649 + 20.086 = 31.842

Step 3: Divide each by total
P₁ = 7.389 / 31.842 = 0.232 (23.2%)
P₂ = 2.718 / 31.842 = 0.085 (8.5%)
P₃ = 1.649 / 31.842 = 0.052 (5.2%)
P₄ = 20.086 / 31.842 = 0.631 (63.1%)

Step 4: Verify sum = 1
0.232 + 0.085 + 0.052 + 0.631 = 1.000 ✅
```

**Why use softmax?**
- Converts any numbers to valid probabilities
- Preserves order (largest input → largest probability)
- Differentiable (can use in neural network training)

---

### **4. Transformer Layer Computation**

**Purpose:** Process and transform input representations

**Complete Formula:**
```
MultiHeadAttention(X) = Concat(head₁, head₂, ..., headₕ)Wᴼ

Where each head:
headᵢ = Attention(XWᵢQ, XWᵢK, XWᵢV)

Then:
Y = LayerNorm(X + MultiHeadAttention(X))
Z = LayerNorm(Y + FeedForward(Y))

FeedForward(Y) = ReLU(YW₁ + b₁)W₂ + b₂
```

**Step-by-Step Example:**

```
Input: X = [embedding of "Random Forest achieved 99%"]

Step 1: Multi-Head Attention
─────────────────────────────
# 8 heads, each looking at different aspects

Head 1: Focuses on syntax (word relationships)
Head 2: Focuses on semantics (meaning)
Head 3: Focuses on entities (Random Forest, 99%)
Head 4: Focuses on actions (achieved)
...etc

Each head computes:
Attention(Q, K, V) = softmax(QKᵀ/√d)V

Concatenate all heads:
MultiHead = [Head1 | Head2 | Head3 | ... | Head8]

Project back to original size:
Output₁ = MultiHead × Wᴼ


Step 2: Add & Normalize
───────────────────────
# Residual connection (helps gradient flow)
Y = LayerNorm(X + Output₁)

LayerNorm formula:
          x - μ
LN(x) = ───────── × γ + β
           σ

Where:
μ = mean of layer activations
σ = standard deviation
γ, β = learned parameters


Step 3: Feed-Forward Network
─────────────────────────────
# Two linear transformations with ReLU

FFN(Y) = ReLU(Y × W₁ + b₁) × W₂ + b₂

Example dimensions:
Y: [1, 768]
W₁: [768, 3072]  → Expand 4x
b₁: [3072]
ReLU: max(0, x)
W₂: [3072, 768]  → Compress back
b₂: [768]

Output: [1, 768]


Step 4: Another Add & Normalize
────────────────────────────────
Z = LayerNorm(Y + FFN(Y))


Final output Z goes to next layer!
Repeat 12-24 times (depending on model size)
```

---

### **5. Token Probability Calculation**

**Purpose:** Predict next word in sequence

**Formula:**
```
P(wₜ | w₁, w₂, ..., wₜ₋₁) = softmax(Hₜ × Wᵉ)

Where:
• Hₜ = hidden state at position t
• Wᵉ = embedding matrix
• Output = probability distribution over vocabulary
```

**Step-by-Step Example:**

```
Context: "Random Forest achieved"
Task: Predict next word

Step 1: Pass through transformer
───────────────────────────────
Input tokens: [Random, Forest, achieved]
After all transformer layers:
Hₜ = [0.23, 0.67, 0.89, ..., 0.45]  (768 dimensions)


Step 2: Project to vocabulary size
──────────────────────────────────
Vocabulary size = 50,000 words

Logits = Hₜ × Wᵉ
       = [768] × [768, 50000]
       = [50000]  (one score per word)

Example logits:
Word "the":      2.3
Word "a":        1.8
Word "99%":      5.7  ← Highest score!
Word "banana":   0.1
Word "high":     4.2
...


Step 3: Apply softmax
─────────────────────
Convert logits to probabilities:

P("the")    = e^2.3 / Z = 0.05 (5%)
P("a")      = e^1.8 / Z = 0.03 (3%)
P("99%")    = e^5.7 / Z = 0.67 (67%) ← Most likely!
P("banana") = e^0.1 / Z = 0.01 (1%)
P("high")   = e^4.2 / Z = 0.15 (15%)
...

Where Z = sum of all e^(logits)


Step 4: Sample next token
──────────────────────────
# Temperature = 0.7 (controls randomness)

Adjusted probabilities = softmax(logits / temperature)

Higher temperature → more random
Lower temperature → more deterministic

With temp=0.7:
P("99%") = 0.73 (73%)
P("high") = 0.18 (18%)
...

Randomly sample: "99%" selected! ✅


Step 5: Continue generation
────────────────────────────
New context: "Random Forest achieved 99%"
Repeat process to predict next word...
Continue until END token or max length
```

---

## 🔄 Complete System Flow with Math

```
┌──────────────────────────────────────────────────────────┐
│  USER INPUT: "What algorithm is most accurate?"          │
└────────────────────┬─────────────────────────────────────┘
                     │
                     ↓
            ┌─────────────────┐
            │  TOKENIZATION   │
            │                 │
            │  "What" → 2054  │
            │  "algorithm" → │
            │     15234       │
            │  "most" → 1567  │
            │  "accurate" → │
            │     8923        │
            └────────┬────────┘
                     │
                     ↓
            ┌─────────────────┐
            │   EMBEDDING     │
            │                 │
            │  [2054, 15234,  │
            │   1567, 8923]   │
            │       ↓         │
            │  [0.23, 0.67,   │
            │   0.89, ...]    │
            │  (768-dim vec)  │
            └────────┬────────┘
                     │
         ┌───────────┴───────────┐
         │                       │
         ↓                       ↓
┌──────────────────┐    ┌──────────────────┐
│   CHROMADB       │    │    NEO4J         │
│                  │    │                  │
│ For each doc:    │    │ MATCH (e)        │
│ similarity =     │    │ WHERE e.name     │
│ cos(query, doc)  │    │ CONTAINS 'acc'   │
│                  │    │                  │
│ Top 2 docs:      │    │ Results:         │
│ • Doc_Results    │    │ • Random Forest  │
│   (sim: 0.87)    │    │ • 99.99%         │
│ • Doc_Abstract   │    │ • SVM            │
│   (sim: 0.75)    │    │                  │
└────────┬─────────┘    └────────┬─────────┘
         │                       │
         └───────────┬───────────┘
                     │
                     ↓
         ┌───────────────────────┐
         │  CONTEXT ASSEMBLY     │
         │                       │
         │  Prompt = f"""        │
         │  Context: {docs}      │
         │  Entities: {graph}    │
         │  Question: {query}    │
         │  Answer:              │
         │  """                  │
         └───────────┬───────────┘
                     │
                     ↓
         ┌───────────────────────┐
         │  TRANSFORMER (Qwen)   │
         │                       │
         │ For layer in 1..24:   │
         │   X = MultiHead(X)    │
         │   X = LayerNorm(X)    │
         │   X = FFN(X)          │
         │   X = LayerNorm(X)    │
         │                       │
         │ Logits = X × W        │
         │ Probs = softmax(L)    │
         │                       │
         │ Generate tokens:      │
         │ "Random" (P=0.85)     │
         │ "Forest" (P=0.90)     │
         │ "achieved" (P=0.82)   │
         │ "99.99%" (P=0.88)     │
         │ ...                   │
         └───────────┬───────────┘
                     │
                     ↓
         ┌───────────────────────┐
         │   FINAL ANSWER        │
         │                       │
         │ "Random Forest        │
         │  algorithm achieved   │
         │  the highest accuracy │
         │  of 99.99%..."        │
         └───────────────────────┘
```

---

## 📊 Complexity Analysis

### **Time Complexity:**

| Operation | Complexity | Explanation |
|-----------|-----------|-------------|
| Entity Extraction | O(n) | Linear scan of query words |
| Embedding | O(n) | Tokenize + lookup (n = query length) |
| ChromaDB Search | O(m × d) | Compare with m docs, d dimensions |
| Neo4j Query | O(V + E) | Graph traversal (V=nodes, E=edges) |
| Attention | O(n²×d) | All-to-all comparison |
| FFN | O(n×d²) | Matrix multiplication |
| Token Generation | O(k×n²×d) | k tokens, each requires full attention |

**Overall:** O(k×n²×d) dominated by attention mechanism

### **Space Complexity:**

| Component | Space | Explanation |
|-----------|-------|-------------|
| Model Parameters | 3 GB | 1.5B parameters × 2 bytes (fp16) |
| Embeddings | 768 MB | 1M tokens × 768 dim × 1 byte |
| Attention Cache | 512 MB | KV cache for generation |
| Graph Database | 100 MB | Nodes + relationships |

**Total:** ~4-5 GB RAM required

---

## 🎯 Optimization Strategies

### **1. Reduce Context Size**
```
Before: 4000 tokens → O(4000²) = 16M operations
After:  1000 tokens → O(1000²) = 1M operations
Speedup: 16x faster!
```

### **2. Use Smaller Model**
```
7B model: 14GB memory, 7B operations/forward pass
1.5B model: 3GB memory, 1.5B operations/forward pass
Speedup: 4.7x faster!
```

### **3. Cache Computed Values**
```
# KV Caching in attention
Instead of recomputing attention for all previous tokens:
Cache Key and Value matrices
Reuse for next token generation
Speedup: 2-3x faster generation!
```

### **4. Quantization**
```
FP32: 4 bytes per parameter
FP16: 2 bytes per parameter
INT8: 1 byte per parameter

1.5B params:
FP32: 6 GB
FP16: 3 GB (what we use)
INT8: 1.5 GB (future optimization)
```

---

## 🎓 Key Formulas Reference Card

```
┌─────────────────────────────────────────────────────────────┐
│                   ESSENTIAL FORMULAS                        │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  1. COSINE SIMILARITY                                       │
│     cos(θ) = (A·B) / (||A|| × ||B||)                       │
│                                                             │
│  2. ATTENTION                                               │
│     Attention(Q,K,V) = softmax(QKᵀ/√d) × V                 │
│                                                             │
│  3. SOFTMAX                                                 │
│     softmax(xᵢ) = e^xᵢ / Σⱼ(e^xⱼ)                          │
│                                                             │
│  4. LAYER NORMALIZATION                                     │
│     LN(x) = γ(x-μ)/σ + β                                   │
│                                                             │
│  5. CROSS ENTROPY LOSS                                      │
│     L = -Σᵢ yᵢ log(ŷᵢ)                                     │
│                                                             │
│  6. TEMPERATURE SAMPLING                                    │
│     P(x) = softmax(logits / T)                             │
│     T=1: normal, T>1: random, T<1: deterministic           │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

**That's the complete mathematical foundation of your RAG system!** 🎉
