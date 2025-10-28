"""
=============================================================================
HYBRID RAG SYSTEM - Graph + Vector Based Retrieval with Unified Scoring
=============================================================================
Flow (as per Excel sheet):
1. User Query → Intent & Entity Extraction (using Marvin AI)
2. PARALLEL RETRIEVAL:
   - Graph Based: Cypher Query → Retrieve Sections → Score
   - Vector Based: BGE Embeddings → Cosine Similarity → Retrieve Sections → Score
3. Normalize Scores (Min-Max Normalization)
4. Unified Score = (Graph Score + Vector Score) / 2
5. Pick Top N Sections
6. Generate Answer using Top N context
7. Validate Answer

Author: Sahil
Date: October 2025
"""

# =============================================================================
# IMPORTS
# =============================================================================
import os
import json
import re
from typing import List, Dict, Tuple, Any

# Load environment variables from .env file
from dotenv import load_dotenv
load_dotenv()

# Vector Database & Graph Database
from chromadb import Client
from chromadb.config import Settings
from neo4j import GraphDatabase

# AI/ML Libraries
from transformers import AutoTokenizer, AutoModelForCausalLM
import torch
import numpy as np

# Marvin AI for Intent/Entity Extraction
import marvin
from pydantic import BaseModel, Field

# =============================================================================
# GLOBAL CONFIGURATION
# =============================================================================

# Model Cache (to avoid reloading)
_model_cache = {"tokenizer": None, "model": None}

# Neo4j Configuration
NEO4J_URI = "neo4j://127.0.0.1:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "12345678"

# Qwen Model Configuration
QWEN_MODEL = "Qwen/Qwen2.5-1.5B-Instruct"

# Retrieval Configuration
TOP_N_SECTIONS = 3
GRAPH_WEIGHT = 0.5
VECTOR_WEIGHT = 0.5


# =============================================================================
# STEP 1: LOAD DATA & SETUP
# =============================================================================

def load_json_data(json_path):
    """Load the lung cancer research paper JSON"""
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data.get("Sections", {})


def setup_chromadb(json_path):
    """Setup ChromaDB with sections"""
    chroma_client = Client(Settings(
        is_persistent=True,
        persist_directory="./chroma"
    ))
    collection = chroma_client.get_or_create_collection(name="lung_cancer_hybrid")
    
    sections = load_json_data(json_path)
    
    for section_name, section_data in sections.items():
        text = ""
        if isinstance(section_data, dict):
            text = section_data.get("text", section_data.get("Text", ""))
        
        if text and text.strip():
            try:
                collection.add(
                    documents=[text],
                    metadatas=[{"section": section_name}],
                    ids=[section_name]
                )
            except Exception as e:
                print(f"⚠️  Could not add {section_name}: {e}")
    
    return collection


# =============================================================================
# STEP 2: INTENT & ENTITY EXTRACTION (Using Marvin AI)
# =============================================================================

class QueryAnalysis(BaseModel):
    """Structured output for query analysis using Marvin"""
    intent: str = Field(description="The main intent: symptoms, causes, treatment, diagnosis, prevention, methodology, results, or general")
    entities: List[str] = Field(description="Medical terms, disease names, ML/AI concepts extracted from the query")
    keywords: List[str] = Field(description="Important keywords for searching")


def extract_intent_and_entities(query: str) -> Tuple[str, List[str]]:
    """
    🤖 AI-Powered Intent and Entity Extraction using Marvin
    
    Uses Marvin AI (powered by OpenAI) to intelligently extract structured information
    from natural language queries.
    
    Args:
        query (str): User's natural language question
        
    Returns:
        Tuple[str, List[str]]: (intent, entities)
        
    Example:
        >>> extract_intent_and_entities("What are the symptoms of Lung Cancer?")
        ("symptoms", ["lung cancer", "symptoms"])
    """
    # Check if OpenAI API key is set
    if not os.getenv("OPENAI_API_KEY"):
        print("⚠️  OPENAI_API_KEY not found in environment")
        print("   Falling back to simple keyword extraction...")
        return _fallback_extraction(query)
    
    try:
        print("🤖 Using Marvin AI for extraction...")
        
        # Use Marvin's AI extraction
        analysis = marvin.cast(
            query,
            target=QueryAnalysis,
            instructions="""
            Extract the intent and entities from this medical/research query.
            
            Intents can be: symptoms, causes, treatment, diagnosis, prevention, methodology, results, general
            
            Entities include:
            - Medical terms: lung cancer, tumor, disease, patient, etc.
            - Symptoms: cough, fatigue, weight loss, pain, fever, etc.
            - ML/AI terms: deep learning, CNN, neural network, classification, accuracy, etc.
            
            Be precise and extract all relevant medical and technical entities.
            """
        )
        
        intent = analysis.intent
        entities = analysis.entities
        
        print(f"✅ Marvin AI Extraction Complete:")
        print(f"   📌 Intent: {intent}")
        print(f"   📌 Entities: {entities}")
        print(f"   📌 Keywords: {analysis.keywords}")
        
        return intent, entities
        
    except Exception as e:
        print(f"⚠️  Marvin extraction failed: {str(e)}")
        print("   Falling back to simple keyword extraction...")
        return _fallback_extraction(query)


def _fallback_extraction(query: str) -> Tuple[str, List[str]]:
    """
    Fallback keyword-based extraction when Marvin AI is unavailable.
    
    Args:
        query (str): User's question
        
    Returns:
        Tuple[str, List[str]]: (intent, entities)
    """
    # Simple keyword-based extraction
    query_lower = query.lower()
    intent = "general"
    
    # Intent Detection
    if any(word in query_lower for word in ["symptom", "sign", "indicator"]):
        intent = "symptoms"
    elif any(word in query_lower for word in ["cause", "reason", "why", "risk"]):
        intent = "causes"
    elif any(word in query_lower for word in ["treatment", "cure", "therapy"]):
        intent = "treatment"
    elif any(word in query_lower for word in ["diagnos", "detect", "test"]):
        intent = "diagnosis"
    elif any(word in query_lower for word in ["prevent", "avoid"]):
        intent = "prevention"
    elif any(word in query_lower for word in ["method", "approach", "algorithm"]):
        intent = "methodology"
    elif any(word in query_lower for word in ["result", "accuracy", "performance"]):
        intent = "results"
    
    # Entity Extraction
    entities = []
    medical_terms = [
        "lung cancer", "cancer", "tumor", "disease", "patient",
        "smoking", "tobacco", "cough", "fatigue", "weight loss",
        "deep learning", "machine learning", "neural network", "cnn",
        "classification", "detection", "accuracy", "model"
    ]
    for term in medical_terms:
        if term in query_lower:
            entities.append(term)
    
    print(f"   📌 Intent: {intent}")
    print(f"   📌 Entities: {entities}")
    
    return intent, entities


# =============================================================================
# STEP 3: GRAPH-BASED RETRIEVAL (Neo4j)
# =============================================================================

class Neo4jConnector:
    """
    Neo4j Graph Database Connector for entity-based retrieval.
    
    Manages connection to Neo4j and executes Cypher queries to find
    related entities and calculate section relevance scores.
    """
    
    def __init__(self, uri: str, user: str, password: str):
        """Initialize Neo4j driver connection."""
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
    
    def close(self):
        """Close the Neo4j driver connection."""
        self.driver.close()
    
    def create_cypher_query_and_retrieve(
        self, 
        intent: str, 
        entities: List[str], 
        sections_data: Dict[str, Any]
    ) -> Dict[str, float]:
        """
        Create Cypher Query based on intent and entities, then score sections.
        
        Args:
            intent (str): User's query intent (e.g., "symptoms", "treatment")
            entities (List[str]): Extracted entities (e.g., ["lung cancer"])
            sections_data (Dict): Paper sections with text content
            
        Returns:
            Dict[str, float]: Section names mapped to graph-based scores
        """
        # Query Neo4j graph for related entities
        with self.driver.session() as session:
            results = []
            for entity in entities:
                query = """
                MATCH (n) 
                WHERE toLower(n.name) CONTAINS $entity 
                RETURN n.name as name, labels(n) as labels
                LIMIT 5
                """
                try:
                    result = session.run(query, entity=entity.lower())
                    results.extend([record.data() for record in result])
                except Exception as e:
                    print(f"⚠️  Graph query failed: {e}")
        
        # Calculate scores for each section based on entity/intent matching
        section_scores = {}
        
        for section_name, section_data in sections_data.items():
            text = ""
            if isinstance(section_data, dict):
                text = section_data.get("text", section_data.get("Text", ""))
            
            text_lower = text.lower()
            score = 0.0
            
            # Score based on entity presence (1.0 per entity)
            for entity in entities:
                if entity in text_lower:
                    score += 1.0
            
            # Score based on intent matching (2.0 bonus)
            if intent in text_lower or intent in section_name.lower():
                score += 2.0
            
            # Bonus for graph results (0.5 per match)
            for result in results:
                if result.get('name', '').lower() in text_lower:
                    score += 0.5
            
            section_scores[section_name] = {
                'text': text[:500],  # Store excerpt
                'graph_score': score
            }
        
        return section_scores


# =============================================================================
# STEP 4: VECTOR-BASED RETRIEVAL (ChromaDB + BGE-base embeddings)
# =============================================================================

def vector_based_retrieval(query, collection, n_results=10):
    """
    Use BGE-base embeddings (built into ChromaDB) to:
    1. Generate Query Embedding
    2. Calculate Cosine Similarity with existing sections
    3. Retrieve Sections with Scores
    """
    try:
        results = collection.query(
            query_texts=[query],
            n_results=n_results,
            include=['documents', 'metadatas', 'distances']
        )
        
        section_scores = {}
        
        if results['ids'] and results['ids'][0]:
            for i, section_id in enumerate(results['ids'][0]):
                # ChromaDB returns distances, convert to similarity score
                # Lower distance = higher similarity
                distance = results['distances'][0][i]
                similarity_score = 1.0 / (1.0 + distance)  # Convert distance to similarity
                
                section_scores[section_id] = {
                    'text': results['documents'][0][i][:500],
                    'vector_score': similarity_score
                }
        
        return section_scores
    
    except Exception as e:
        print(f"⚠️  Vector retrieval failed: {e}")
        return {}


# =============================================================================
# STEP 5: UNIFIED SCORE & NORMALIZATION
# =============================================================================

def normalize_and_unify_scores(graph_scores, vector_scores):
    """
    1. Normalize Graph Scores (0-1 range)
    2. Normalize Vector Scores (0-1 range)
    3. Calculate Unified Score = (Graph Score + Vector Score) / 2
    4. Sort by Unified Score
    """
    # Combine all sections in deterministic order: prefer sections present in graph first,
    # then those from vector retrieval. Using list(dict.fromkeys(...)) keeps order
    all_sections = list(dict.fromkeys(list(graph_scores.keys()) + list(vector_scores.keys())))

    unified_results = {}

    # Extract raw scores for normalization (preserve order of all_sections)
    graph_vals_raw = [graph_scores.get(s, {}).get('graph_score', 0.0) for s in all_sections]
    vector_vals_raw = [vector_scores.get(s, {}).get('vector_score', 0.0) for s in all_sections]
    
    # Min-Max Normalization
    def normalize(values):
        if not values or max(values) == min(values):
            return [0.5] * len(values)
        min_val, max_val = min(values), max(values)
        return [(v - min_val) / (max_val - min_val) for v in values]
    
    graph_normalized = normalize(graph_vals_raw)
    vector_normalized = normalize(vector_vals_raw)
    
    # Calculate unified scores
    for i, section in enumerate(all_sections):
        raw_g = graph_vals_raw[i]
        raw_v = vector_vals_raw[i]
        g_score = graph_normalized[i]
        v_score = vector_normalized[i]
        unified_score = (g_score + v_score) / 2.0

        # Get text (prefer vector result as it's actual content)
        text = vector_scores.get(section, {}).get('text', 
                graph_scores.get(section, {}).get('text', ''))

        unified_results[section] = {
            'raw_graph_score': raw_g,
            'raw_vector_score': raw_v,
            'graph_score': g_score,
            'vector_score': v_score,
            'unified_score': unified_score,
            'text': text
        }
    
    # Sort by unified score
    sorted_results = sorted(
        unified_results.items(), 
        key=lambda x: x[1]['unified_score'], 
        reverse=True
    )

    # Also return normalization metadata for transparency (min/max for each)
    norm_info = {
        'graph_min': min(graph_vals_raw) if graph_vals_raw else 0.0,
        'graph_max': max(graph_vals_raw) if graph_vals_raw else 0.0,
        'vector_min': min(vector_vals_raw) if vector_vals_raw else 0.0,
        'vector_max': max(vector_vals_raw) if vector_vals_raw else 0.0,
    }

    return sorted_results, norm_info


# =============================================================================
# STEP 6: PICK TOP N SECTIONS
# =============================================================================

def pick_top_n(sorted_results, n=3, norm_info=None):
    """Select top N sections and print a clear table with raw & normalized scores.

    Args:
        sorted_results: list of (section, score_dict) tuples sorted by unified_score
        n: number of sections to pick
        norm_info: optional dict containing min/max used for normalization
    """
    top_n = sorted_results[:n]

    # Print a neat table header
    print("\n" + "="*90)
    print("📊 TOP SECTIONS (Graph + Vector Scores) - Detailed View")
    print("="*90)
    print(f"{'Rank':<4} | {'Section':<30} | {'Raw(G)':>7} | {'Raw(V)':>7} | {'Norm(G)':>7} | {'Norm(V)':>7} | {'Unified':>7}")
    print("-"*90)

    for rank, (section, scores) in enumerate(top_n, 1):
        raw_g = scores.get('raw_graph_score', 0.0)
        raw_v = scores.get('raw_vector_score', 0.0)
        g = scores.get('graph_score', 0.0)
        v = scores.get('vector_score', 0.0)
        u = scores.get('unified_score', 0.0)

        print(f"{rank:<4} | {section[:30]:<30} | {raw_g:7.3f} | {raw_v:7.3f} | {g:7.3f} | {v:7.3f} | {u:7.3f}")

    print("-"*90)
    if norm_info:
        print("Normalization info:")
        print(f"  Graph raw min={norm_info['graph_min']:.3f}, max={norm_info['graph_max']:.3f}")
        print(f"  Vector raw min={norm_info['vector_min']:.3f}, max={norm_info['vector_max']:.3f}")

    # Short Learning-to-Rank explanation
    print("\nLearning-to-Rank (LTR) explanation:")
    print("  - We normalized Graph and Vector scores to [0,1] using min-max normalization.")
    print("  - Unified score = average(normalized_graph, normalized_vector).")
    print("  - Top sections are chosen by highest unified score (balance between graph and vector signals).\n")

    # Also show text preview below each top section
    for rank, (section, scores) in enumerate(top_n, 1):
        print(f"\n🏆 Rank {rank}: {section}")
        print(f"   📄 Text Preview: {scores.get('text','')[:300]}...")

    return top_n


# =============================================================================
# STEP 7: LOAD LLM MODEL (Qwen 2.5)
# =============================================================================

def load_qwen_model():
    """Load and cache Qwen model"""
    global _model_cache
    
    if _model_cache["tokenizer"] and _model_cache["model"]:
        return _model_cache["tokenizer"], _model_cache["model"]
    
    print("\n🔄 Loading Qwen 2.5-1.5B-Instruct model...")
    
    model_name = "Qwen/Qwen2.5-1.5B-Instruct"
    
    try:
        tokenizer = AutoTokenizer.from_pretrained(model_name)
        model = AutoModelForCausalLM.from_pretrained(
            model_name,
            dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
            device_map="auto",
            low_cpu_mem_usage=True
        )
        
        _model_cache["tokenizer"] = tokenizer
        _model_cache["model"] = model
        
        print("✅ Model loaded!")
        return tokenizer, model
    
    except Exception as e:
        print(f"❌ Model loading failed: {e}")
        return None, None


# =============================================================================
# STEP 8: GENERATE ANSWER
# =============================================================================

def generate_answer(query, top_n_sections):
    """Generate answer using Top N sections as context"""
    
    # Create context from top N sections
    context_parts = []
    for i, (section, scores) in enumerate(top_n_sections, 1):
        context_parts.append(f"[Section {i}: {section}]\n{scores['text'][:500]}")  # Limit context size
    
    context = "\n\n".join(context_parts)
    
    # Create improved prompt
    prompt = f"""You are a medical research assistant. Answer the question DIRECTLY and CONCISELY using ONLY the information from the context below.

Context from research paper:
{context}

Question: {query}

Instructions:
- Answer ONLY what is asked
- Use information ONLY from the context above
- Be specific and direct
- If the question asks for a list (e.g., symptoms), provide a comma-separated list
- Keep the answer under 50 words

Answer:"""
    
    # Load model
    tokenizer, model = load_qwen_model()
    
    if not tokenizer or not model:
        return "Model unavailable. Please check the installation."
    
    # Generate
    print("\n🤖 Generating answer...")
    inputs = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=768)
    inputs = {k: v.to(model.device) for k, v in inputs.items()}
    
    with torch.no_grad():
        output = model.generate(
            **inputs,
            max_new_tokens=80,  # Shorter for concise answers
            temperature=0.2,    # Lower for more focused answers
            do_sample=True,
            top_p=0.85,
            pad_token_id=tokenizer.eos_token_id,
            eos_token_id=tokenizer.eos_token_id
        )
    
    full_response = tokenizer.decode(output[0], skip_special_tokens=True)
    
    # Extract answer (only the part after "Answer:")
    if "Answer:" in full_response:
        answer = full_response.split("Answer:")[-1].strip()
    else:
        answer = full_response.replace(prompt, "").strip()
    
    # Stop at first question mark or newline followed by question
    # (removes extra generated questions)
    if "?" in answer:
        parts = answer.split("?")
        # Keep only first sentence if it's an answer, not a question
        if not any(q in parts[0].lower() for q in ["what", "how", "why", "when", "where", "which"]):
            answer = parts[0].strip()
        else:
            # First part is a question, skip it
            answer = parts[1].strip() if len(parts) > 1 else parts[0]
    
    # Remove any trailing incomplete sentences or multiple choice options
    stop_phrases = [
        "Human:", "Question:", "Possible answers:", 
        "A)", "B)", "C)", "D)", "Multiple choice:"
    ]
    for phrase in stop_phrases:
        if phrase in answer:
            answer = answer.split(phrase)[0].strip()
    
    # Remove duplicate sentences
    sentences = [s.strip() for s in answer.split('.') if s.strip()]
    unique_sentences = []
    seen = set()
    for sentence in sentences:
        clean = sentence.lower().strip()
        if clean and clean not in seen:
            unique_sentences.append(sentence)
            seen.add(clean)
    
    answer = '. '.join(unique_sentences)
    if answer and not answer.endswith('.'):
        answer += '.'
    
    return answer


# =============================================================================
# STEP 9: MAIN HYBRID RAG PIPELINE
# =============================================================================

def hybrid_rag_query(
    question, 
    json_path, 
    neo4j_uri="neo4j://127.0.0.1:7687",
    neo4j_user="neo4j",
    neo4j_password="12345678",
    top_n=3
):
    """
    Complete Hybrid RAG Pipeline following Excel flow:
    1. Intent & Entity Extraction
    2. Graph-Based Retrieval → Scores
    3. Vector-Based Retrieval → Scores
    4. Normalize & Unify Scores
    5. Pick Top N
    6. Generate Answer
    """
    
    print("\n" + "="*70)
    print("🚀 HYBRID RAG SYSTEM - Graph + Vector Based")
    print("="*70)
    
    # Step 1: Extract Intent & Entities
    print("\n🔄 STEP 1: Intent & Entity Extraction")
    intent, entities = extract_intent_and_entities(question)
    
    # Load data
    sections_data = load_json_data(json_path)
    
    # Step 2: Graph-Based Retrieval
    print("\n🔄 STEP 2: Graph-Based Retrieval (Neo4j)")
    neo = Neo4jConnector(neo4j_uri, neo4j_user, neo4j_password)
    graph_scores = neo.create_cypher_query_and_retrieve(intent, entities, sections_data)
    neo.close()
    print(f"✅ Graph retrieval complete: {len(graph_scores)} sections scored")
    
    # Step 3: Vector-Based Retrieval
    print("\n🔄 STEP 3: Vector-Based Retrieval (ChromaDB + BGE)")
    collection = setup_chromadb(json_path)
    vector_scores = vector_based_retrieval(question, collection, n_results=10)
    print(f"✅ Vector retrieval complete: {len(vector_scores)} sections scored")
    
    # Step 4: Normalize & Unify Scores
    print("\n🔄 STEP 4: Normalizing & Unifying Scores")
    sorted_results, norm_info = normalize_and_unify_scores(graph_scores, vector_scores)
    print(f"✅ Unified scoring complete: {len(sorted_results)} total sections")
    
    # Step 5: Pick Top N
    print(f"\n🔄 STEP 5: Selecting Top {top_n} Sections")
    top_n_sections = pick_top_n(sorted_results, n=top_n, norm_info=norm_info)
    
    # Step 6: Generate Answer
    print("\n🔄 STEP 6: Generating Answer with LLM")
    answer = generate_answer(question, top_n_sections)
    
    # Display Final Result
    print("\n" + "="*70)
    print("📘 QUESTION:")
    print("="*70)
    print(question)
    print("\n" + "="*70)
    print("💡 ANSWER:")
    print("="*70)
    print(answer)
    print("\n" + "="*70)
    
    return answer


# =============================================================================
# MAIN PROGRAM
# =============================================================================

if __name__ == "__main__":
    json_path = "lung_cancer_fixed.json"
    
    # Example query
    question = input("\n❓ Enter your question about lung cancer: ").strip()
    if not question:
        question = "What are the symptoms of lung cancer?"
    
    # Run hybrid RAG
    hybrid_rag_query(
        question=question,
        json_path=json_path,
        top_n=3  # Pick top 3 sections
    )
    
    print("\n✅ Hybrid RAG system complete!")
    print("📊 This system combined Graph + Vector scores for better results!")
