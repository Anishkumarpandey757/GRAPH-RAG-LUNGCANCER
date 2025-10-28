# 🎯 Quick Score Calculation Guide

## Your Question: "What are the symptoms of lung cancer?"

---

## 🔢 **STEP-BY-STEP CALCULATION**

### **INTRODUCTION SECTION (Rank #1)**

```
┌─────────────────────────────────────────────────────────────┐
│  STEP 1: GRAPH SCORING (Knowledge Graph Paths)             │
└─────────────────────────────────────────────────────────────┘

Intent: "symptoms"
Entities: ["lung cancer"]

PATH 1: Intent matches "introduction" keyword
   symptoms → introduction ✅
   Score: +2.0 points

PATH 2: Entity "lung cancer" found in text
   lung cancer → Introduction text ✅
   Score: +0.5 points

PATH 3: Entity appears 3 times in text
   Frequency bonus: min(3 × 0.1, 0.5) ✅
   Score: +0.5 points

📊 RAW GRAPH SCORE = 2.0 + 0.5 + 0.5 = 3.0


┌─────────────────────────────────────────────────────────────┐
│  STEP 2: VECTOR SCORING (Semantic Similarity)              │
└─────────────────────────────────────────────────────────────┘

Query Embedding:    [0.12, -0.45, 0.78, ..., 0.34]
Section Embedding:  [0.15, -0.42, 0.81, ..., 0.29]

ChromaDB Distance: 0.820
   
FORMULA: similarity = 1 / (1 + distance)
         = 1 / (1 + 0.820)
         = 1 / 1.820
         = 0.550

📊 RAW VECTOR SCORE = 0.550


┌─────────────────────────────────────────────────────────────┐
│  STEP 3: MIN-MAX NORMALIZATION                             │
└─────────────────────────────────────────────────────────────┘

All section scores:
Graph: [0.0, 0.5, 1.0, 2.0, 3.0, 3.0, 3.0]
Vector: [0.346, 0.350, 0.413, 0.429, 0.550]

Min/Max values:
   Graph:  min=0.000, max=3.000
   Vector: min=0.346, max=0.550

FORMULA: x' = (x - x_min) / (x_max - x_min)

Normalize Graph:
   norm_g = (3.0 - 0.0) / (3.0 - 0.0)
          = 3.0 / 3.0
          = 1.000 ✅

Normalize Vector:
   norm_v = (0.550 - 0.346) / (0.550 - 0.346)
          = 0.204 / 0.204
          = 1.000 ✅


┌─────────────────────────────────────────────────────────────┐
│  STEP 4: UNIFIED SCORE (Average)                           │
└─────────────────────────────────────────────────────────────┘

FORMULA: unified = (norm_graph + norm_vector) / 2

unified = (1.000 + 1.000) / 2
        = 2.000 / 2
        = 1.000 🏆

═══════════════════════════════════════════════════════════════
FINAL RESULT: Introduction = 1.000 (RANK #1) 🥇
═══════════════════════════════════════════════════════════════
```

---

## 📊 **COMPARISON TABLE**

| Section | Raw(G) | Raw(V) | How Graph Score Got 3.0 | How Vector Score Calculated |
|---------|--------|--------|------------------------|----------------------------|
| **Introduction** | 3.0 | 0.550 | Intent match(+2.0) + Entity(+0.5) + Frequency(+0.5) | distance=0.820 → 1/(1+0.820)=0.550 |
| **Abstract** | 3.0 | 0.429 | Same as above | distance=1.331 → 1/(1+1.331)=0.429 |
| **Algorithm** | 3.0 | 0.413 | Same as above | distance=1.418 → 1/(1+1.418)=0.413 |

---

## 🎯 **WHY INTRODUCTION WINS?**

Even though all 3 have the same **Graph Score (3.0)**:

```
Introduction has BEST vector score:
   0.550 (highest) → normalized to 1.000
   
Abstract has MEDIUM vector score:
   0.429 (middle) → normalized to 0.409
   
Algorithm has LOWEST vector score:
   0.413 (lowest) → normalized to 0.331
```

### **Final Unified Scores:**

```
Introduction:  (1.000 + 1.000) / 2 = 1.000 🥇
Abstract:      (1.000 + 0.409) / 2 = 0.705 🥈
Algorithm:     (1.000 + 0.331) / 2 = 0.666 🥉
```

**Winner: Introduction!** Best balance of graph paths AND semantic similarity! 🏆

---

## 🔍 **REAL EXAMPLE WITH NUMBERS**

### Question: "What are the symptoms of lung cancer?"

```
┌───────────────────────────────────────────────────────┐
│                  INTRODUCTION                         │
├───────────────────────────────────────────────────────┤
│ Text: "Cancer is a wide term and the most complex    │
│ disease in people's life. General cancer symptoms    │
│ are fatigue, weight loss, pain, cough, fever, lumps" │
└───────────────────────────────────────────────────────┘

GRAPH ANALYSIS:
✅ Section name "Introduction" matches intent "symptoms"
   → Intent keywords: [introduction, abstract, symptom]
   → Match found! +2.0

✅ Text contains "lung cancer" (mentioned 3 times)
   → Entity found! +0.5
   → Frequency bonus: 3 × 0.1 = +0.3 (capped at +0.5)

GRAPH SCORE = 3.0

VECTOR ANALYSIS:
Query: "What are the symptoms of lung cancer?"
   → Embedding: [...0.12, -0.45, 0.78...]

Section: "Cancer is a wide term...fatigue, weight loss, pain..."
   → Embedding: [...0.15, -0.42, 0.81...]

Distance between embeddings: 0.820
Similarity: 1/(1+0.820) = 0.550

VECTOR SCORE = 0.550

NORMALIZATION:
Graph: 3.0 → (3.0-0)/(3.0-0) = 1.000
Vector: 0.550 → (0.550-0.346)/(0.550-0.346) = 1.000

UNIFIED: (1.000 + 1.000) / 2 = 1.000 ✅
```

---

## 💡 **KEY FORMULAS USED**

### 1. **Graph Path Score**
```
score = Σ(path_weight / path_length)
```
- Direct intent match: +2.0
- Entity presence: +0.5
- Frequency bonus: +0.1 per occurrence (max +0.5)

### 2. **Cosine Similarity (Vector)**
```
similarity = 1 / (1 + distance)
```
- ChromaDB gives distance
- We convert to similarity score

### 3. **Min-Max Normalization**
```
x' = (x - x_min) / (x_max - x_min)
```
- Scales all scores to [0, 1]

### 4. **Unified Score**
```
unified = (normalized_graph + normalized_vector) / 2
```
- Averages both methods equally

---

## ✅ **SUMMARY**

**Your scores breakdown:**

| Rank | Section | Why This Score? |
|------|---------|-----------------|
| 🥇 #1 | Introduction (1.000) | **Best graph match** (3.0) + **Best vector similarity** (0.550) = Perfect! |
| 🥈 #2 | Abstract (0.705) | **Same graph match** (3.0) + **Medium vector similarity** (0.429) = Good |
| 🥉 #3 | Algorithm (0.666) | **Same graph match** (3.0) + **Lower vector similarity** (0.413) = OK |

**The vector scores made the difference!** 🎯

---

**See `SCORE_CALCULATION_EXPLAINED.md` for full mathematical details!**
