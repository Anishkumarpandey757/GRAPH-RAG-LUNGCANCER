

import os
import requests
import json
from dotenv import load_dotenv
from chromadb import Client
from chromadb.config import Settings
from neo4j import GraphDatabase
from transformers import AutoTokenizer, AutoModelForCausalLM
import torch
from typing import List, Dict, Tuple, Optional

# Load environment variables
load_dotenv()

# Global cache for model
_model_cache = {"tokenizer": None, "model": None}

# Ollama configuration
OLLAMA_API_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "qwen2.5:3b"  # Local model, no API key needed!


# =============================================================================
# STEP 1: DATA LOADING
# =============================================================================

def load_json_data(json_path: str) -> Dict:
    """Load the lung cancer research paper JSON"""
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data.get("Sections", {})


def setup_chromadb(json_path: str):
    """Setup ChromaDB with sections from JSON"""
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
                print(f"Could not add {section_name}: {e}")
    
    return collection


# =============================================================================
# STEP 2: INTENT & ENTITY EXTRACTION (Using Ollama - Free Local AI!)
# =============================================================================

def extract_intent_and_entities_with_ollama(query: str) -> Tuple[str, List[str]]:
    """
    Model: qwen2.5:3b (already installed)
    """
    
    try:
        print("Using Ollama (Local AI) for extraction...")
        
        # Create prompt for Ollama
        prompt = f"""Extract the intent and entities from this medical/research query.

Query: "{query}"

Instructions:
1. Identify the INTENT (one word): symptoms, causes, treatment, diagnosis, prevention, methodology, results, or general
2. List ENTITIES (comma-separated): medical terms, diseases, symptoms, ML/AI concepts

Format your response EXACTLY like this:
INTENT: <intent>
ENTITIES: <entity1>, <entity2>, <entity3>

Example:
INTENT: symptoms
ENTITIES: lung cancer, cough, fatigue

Now analyze the query above:"""

        # Call Ollama API
        response = requests.post(
            OLLAMA_API_URL,
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.3, 
                    "top_p": 0.9,
                    "max_tokens": 100
                }
            },
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            text = result.get("response", "").strip()
            
            # Parse the response
            intent = "general"
            entities = []
            
            for line in text.split('\n'):
                line = line.strip()
                if line.startswith("INTENT:"):
                    intent = line.replace("INTENT:", "").strip().lower()
                elif line.startswith("ENTITIES:"):
                    entities_str = line.replace("ENTITIES:", "").strip()
                    entities = [e.strip() for e in entities_str.split(',') if e.strip()]
            
            print(f"   Intent: {intent}")
            print(f"   Entities: {entities}")
            return intent, entities
        else:
            print(f"   Ollama API error: {response.status_code}")
            raise Exception("Ollama not responding")
            
    except Exception as e:
        print(f"    Ollama extraction failed: {e}")
        print("     Falling back to keyword extraction...")

def extract_intent_and_entities(query: str) -> Tuple[str, List[str]]:
    """
    Extract Intent and Entities from Query
    Method 1: Ollama (Free Local AI) - Preferred
    Method 2: Keyword matching - Fallback
    """
    
    # Try Ollama first
    try:
        intent, entities = extract_intent_and_entities_with_ollama(query)
        if intent and entities:
            return intent, entities
    except:
        pass
    
    # Fallback: Enhanced keyword-based extraction with Neo4j alignment
    print("   📌 Using keyword-based extraction...")
    query_lower = query.lower()
    
    # Entity patterns for Neo4j alignment
    entity_patterns = {
        "CT scan": ["ct scan", "ct", "computed tomography"],
        "MRI": ["mri", "magnetic resonance", "imaging"],
        "X-ray": ["x-ray", "xray", "radiograph"],
        "PET scan": ["pet scan", "pet", "positron"],
        "machine learning": ["machine learning", "ml", "algorithm"],
        "deep learning": ["deep learning", "dl", "neural network"],
        "accuracy": ["accuracy", "precision", "performance"],
        "smoking": ["smoking", "smoke", "cigarette"],
        "air pollution": ["pollution", "air quality"],
        "genetic risk": ["genetic", "hereditary", "family history"],
        "therapy": ["therapy", "treatment", "intervention"],
        "surgery": ["surgery", "operation", "surgical"],
        "medication": ["medication", "medicine", "drug"],
        "fatigue": ["fatigue", "tired", "exhaustion"],
        "cough": ["cough", "coughing"],
        "pain": ["pain", "ache", "soreness"],
        "fever": ["fever", "temperature", "heat"],
        "weight loss": ["weight loss", "losing weight"]
    }
    
    # Extract entities first
    entities = []
    for entity, patterns in entity_patterns.items():
        if any(pattern in query_lower for pattern in patterns):
            entities.append(entity)
    
    # Intent detection aligned with Neo4j
    intent = "general"  # default
    intent_patterns = {
        "symptoms": ["symptom", "sign", "feel", "experience", "suffer"],
        "causes": ["cause", "reason", "why", "risk", "factor", "lead to"],
        "treatment": ["treatment", "cure", "therapy", "medicine", "heal"],
        "diagnosis": ["diagnos", "detect", "test", "identify", "screen", "scan"],
        "prevention": ["prevent", "avoid", "reduce risk", "protect"],
        "methodology": ["method", "approach", "algorithm", "technique"],
        "results": ["result", "outcome", "accuracy", "performance"]
    }
    
    # Determine intent from query and entities
    for intent_name, patterns in intent_patterns.items():
        if any(pattern in query_lower for pattern in patterns):
            intent = intent_name
            break
    
    # If we found diagnostic entities but no clear intent, set to diagnosis
    if intent == "general" and any(e in ["CT scan", "MRI", "X-ray", "PET scan"] for e in entities):
        intent = "diagnosis"
    
    print(f"   📌 Intent: {intent}")
    print(f"   📌 Entities: {entities}")
    
    return intent, entities
    
    # Enhanced entity extraction with prioritization (longer terms first)
    entities = []
    medical_terms = [
        # Multi-word terms first (more specific)
        "lung cancer", "weight loss", "deep learning", "machine learning", 
        "neural network", "convolutional neural network",
        # Single words
        "cancer", "tumor", "disease", "patient", "smoking", "tobacco", 
        "cough", "fatigue", "pain", "fever", "lumps",
        "cnn", "classification", "detection", "accuracy", "model"
    ]
    
    # Extract longer terms first to avoid overlap
    for term in medical_terms:
        if term in query_lower and term not in entities:
            entities.append(term)
    
    print(f"   📌 Intent: {intent}")
    print(f"   📌 Entities: {entities}")
    
    return intent, entities


# =============================================================================
# STEP 3: GRAPH-BASED RETRIEVAL (Neo4j)
# =============================================================================

class Neo4jConnector:
    """Handle Neo4j database connections and queries"""
    
    def __init__(self, uri: str, user: str, password: str):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
    
    def close(self):
        self.driver.close()
    
    def create_cypher_query_and_retrieve(self, intent: str, entities: List[str], sections_data: Dict) -> Dict:
        """
        Enhanced Cypher Query with Multiple Scoring Paths:
        1. Intent-Entity-Section Path: How sections connect to query intent via entities
        2. Direct Entity Matches: How many query entities are in each section
        3. Related Entity Matches: How many related entities are in each section
        4. Section Importance: How central each section is in the knowledge graph
        5. Text Content Relevance: How well section text matches query

        Returns: Dict with section scores and explanations
        """
        section_scores = {}
        
        with self.driver.session() as session:
            # Query 1: Complex path-based scoring combining multiple relevance signals
            results = session.run("""
                // Match sections related to our intent and query entities
                MATCH (i:Intent {name: $intent})
                OPTIONAL MATCH (s:Section)
                
                // Score 1: Direct intent to section via entities (weight: 2.0)
                OPTIONAL MATCH path1 = (i)-[:RELATES_TO]->(e1:Entity)<-[:HAS_ENTITY]-(s)
                WITH i, s, COUNT(DISTINCT path1) * 2.0 as intent_entity_score
                
                // Score 2: Query entity matches (weight: 1.5)
                OPTIONAL MATCH (s)-[:HAS_ENTITY]->(e2:Entity)
                WHERE e2.name IN $entities
                WITH i, s, intent_entity_score, 
                     COUNT(DISTINCT e2) * 1.5 as entity_match_score
                
                // Score 3: Related entities through intent (weight: 1.0)
                OPTIONAL MATCH (i)-[:RELATES_TO]->(e3:Entity)<-[:HAS_ENTITY]-(s)
                WITH s, intent_entity_score, entity_match_score,
                     COUNT(DISTINCT e3) * 1.0 as related_entity_score
                
                // Score 4: Section importance by relationship count (weight: 0.5)
                OPTIONAL MATCH (s)-[r:HAS_ENTITY]->(:Entity)
                WITH s, intent_entity_score, entity_match_score, 
                     related_entity_score,
                     COUNT(r) * 0.5 as section_importance
                
                // Calculate total score and return
                RETURN 
                    s.name as section_name,
                    s.text as text,
                    intent_entity_score + 
                    entity_match_score + 
                    related_entity_score +
                    section_importance as graph_score,
                    {
                        intent_entity_score: intent_entity_score,
                        entity_match_score: entity_match_score,
                        related_entity_score: related_entity_score,
                        section_importance: section_importance
                    } as score_breakdown
            """, intent=intent, entities=entities)
            
            # Process comprehensive scoring results
            for record in results:
                section_name = record["section_name"]
                if section_name:  # Skip null results
                    text = record["text"]
                    score = record["graph_score"]
                    score_breakdown = record["score_breakdown"]
                    
                    section_scores[section_name] = {
                        "text": text,
                        "graph_score": score,
                        "score_breakdown": score_breakdown
                    }
            
            # Query 2: Add semantic relevance based on section text
            # This adds scores for sections that might not have exact entity matches
            semantic_results = session.run("""
                MATCH (s:Section)
                WHERE 
                    // Look for intent-related terms in text
                    toLower(s.text) CONTAINS toLower($intent)
                    OR
                    // Look for entity-related terms in text
                    ANY(entity IN $entities 
                        WHERE toLower(s.text) CONTAINS toLower(entity))
                RETURN 
                    s.name as section_name,
                    s.text as text,
                    1.0 as semantic_score  // Base semantic match score
            """, intent=intent, entities=entities)
            
            for record in semantic_results:
                section_name = record["section_name"]
                if section_name:
                    text = record["text"]
                    semantic_score = record["semantic_score"]
                    
                    if section_name in section_scores:
                        section_scores[section_name]["graph_score"] += semantic_score
                        section_scores[section_name]["score_breakdown"]["semantic_score"] = semantic_score
                    else:
                        section_scores[section_name] = {
                            "text": text,
                            "graph_score": semantic_score,
                            "score_breakdown": {"semantic_score": semantic_score}
                        }
        
        # Add any missing sections with zero scores
        for section_name, section_data in sections_data.items():
            if section_name not in section_scores:
                text = ""
                if isinstance(section_data, dict):
                    text = section_data.get("text", section_data.get("Text", ""))
                else:
                    text = str(section_data)
                
                section_scores[section_name] = {
                    "text": text,
                    "graph_score": 0.0,
                    "score_breakdown": {
                        "intent_entity_score": 0.0,
                        "entity_match_score": 0.0,
                        "related_entity_score": 0.0,
                        "section_importance": 0.0,
                        "semantic_score": 0.0
                    }
                }
        
        return section_scores


# =============================================================================
# STEP 4: VECTOR-BASED RETRIEVAL (ChromaDB)
# =============================================================================

def vector_based_retrieval(query: str, collection, n_results: int = 10) -> Dict:
    """
    Vector-Based Retrieval using ChromaDB with Cosine Similarity
    
    FORMULA: Cosine Similarity = (A · B) / (||A|| × ||B||)
    where A = query embedding, B = document embedding
    
    ChromaDB uses cosine distance, we convert to similarity score
    
    Returns: Dict with section scores (higher = more similar)
    """
    try:
        # FORMULA: ChromaDB internally computes Cosine Similarity = (A · B) / (||A|| × ||B||)
        results = collection.query(
            query_texts=[query],
            n_results=n_results,
            include=['documents', 'metadatas', 'distances']
        )
        
        section_scores = {}
        
        if results['ids'] and results['ids'][0]:
            for i, section_id in enumerate(results['ids'][0]):
                # ChromaDB returns L2 (Euclidean) distance by default
                # Convert to cosine similarity-like score
                distance = results['distances'][0][i]
                
                # FORMULA: Cosine Similarity conversion from distance → similarity = 1 / (1 + distance)
                similarity_score = 1.0 / (1.0 + distance)
                
                section_scores[section_id] = {
                    'text': results['documents'][0][i],
                    'vector_score': similarity_score
                }
        
        return section_scores
    
    except Exception as e:
        print(f"  Vector retrieval failed: {e}")
        return {}


# =============================================================================
# STEP 5: UNIFIED SCORE & NORMALIZATION
# =============================================================================

def normalize_and_unify_scores(graph_scores: Dict, vector_scores: Dict) -> Tuple[List, Dict]:
    """
    Normalize and Unify Scores using Min-Max Normalization
    
    Formula: x' = (x - x_min) / (x_max - x_min)
    
    This maps all scores to [0, 1] range where:
    - x_min maps to 0
    - x_max maps to 1
    - All other values scale proportionally
    
    Steps:
    1. Normalize Graph Scores (0-1 range) using Min-Max formula
    2. Normalize Vector Scores (0-1 range) using Min-Max formula
    3. Calculate Unified Score = (Normalized_Graph + Normalized_Vector) / 2
    4. Sort by Unified Score (descending)
    
    Returns:
    - sorted_results: List of sections sorted by unified score
    - norm_info: Dict with normalization metadata (min/max values)
    """
    # Get all unique sections
    all_sections = list(set(list(graph_scores.keys()) + list(vector_scores.keys())))
    
    # Extract raw scores
    graph_vals = [graph_scores.get(s, {}).get('graph_score', 0.0) for s in all_sections]
    vector_vals = [vector_scores.get(s, {}).get('vector_score', 0.0) for s in all_sections]
    
    # Calculate min and max for normalization
    g_min, g_max = (min(graph_vals), max(graph_vals)) if graph_vals else (0, 0)
    v_min, v_max = (min(vector_vals), max(vector_vals)) if vector_vals else (0, 0)
    
    def normalize(val, vmin, vmax):
        """Min-Max Normalization"""
        if vmax - vmin == 0:
            return 0.0  # All values are same, return 0
        # FORMULA: Min-Max Normalization → x' = (x - x_min) / (x_max - x_min)
        return (val - vmin) / (vmax - vmin)
    
    unified_results = {}
    
    for section in all_sections:
        # Get raw scores (default to 0 if section not found)
        raw_g = graph_scores.get(section, {}).get('graph_score', 0.0)
        raw_v = vector_scores.get(section, {}).get('vector_score', 0.0)
        
        # FORMULA: Min-Max Normalization applied to both graph and vector scores
        norm_g = normalize(raw_g, g_min, g_max)
        norm_v = normalize(raw_v, v_min, v_max)
        
        # FORMULA: Unified Score = (Normalized_Graph + Normalized_Vector) / 2
        unified = (norm_g + norm_v) / 2.0
        
        # Get text (prefer graph, fallback to vector)
        text = graph_scores.get(section, {}).get('text', '') or vector_scores.get(section, {}).get('text', '')
        
        unified_results[section] = {
            'raw_graph_score': raw_g,
            'raw_vector_score': raw_v,
            'graph_score': norm_g,
            'vector_score': norm_v,
            'unified_score': unified,
            'text': text
        }
    
    # Sort by unified score
    sorted_results = sorted(
        unified_results.items(),
        key=lambda x: x[1]['unified_score'],
        reverse=True
    )
    
    # Normalization metadata
    norm_info = {
        'graph_min': g_min,
        'graph_max': g_max,
        'vector_min': v_min,
        'vector_max': v_max
    }
    
    return sorted_results, norm_info


# =============================================================================
# STEP 6: PICK TOP N SECTIONS
# =============================================================================

def pick_top_n(sorted_results: List, n: int = 3, norm_info: Optional[Dict] = None) -> List:
    """Select top N sections and display detailed scoring table with breakdowns"""
    
    top_n = sorted_results[:n]
    
    # Print main scoring table
    print("\n" + "="*100)
    print("TOP SECTIONS (Graph + Vector Scores) - Detailed View")
    print("="*100)
    print(f"{'Rank':<4} | {'Section':<30} | {'Raw(G)':>7} | {'Raw(V)':>7} | {'Norm(G)':>7} | {'Norm(V)':>7} | {'Unified':>7}")
    print("-"*100)
    
    for rank, (section, scores) in enumerate(top_n, 1):
        raw_g = scores.get('raw_graph_score', 0.0)
        raw_v = scores.get('raw_vector_score', 0.0)
        g = scores.get('graph_score', 0.0)
        v = scores.get('vector_score', 0.0)
        u = scores.get('unified_score', 0.0)
        
        print(f"{rank:<4} | {section[:30]:<30} | {raw_g:7.3f} | {raw_v:7.3f} | {g:7.3f} | {v:7.3f} | {u:7.3f}")
    
    print("-"*100)
    
    # Print detailed graph score breakdown for top sections
    print("\nDETAILED GRAPH SCORE BREAKDOWN")
    print("="*100)
    print(f"{'Rank':<4} | {'Section':<20} | {'Intent':>7} | {'Entity':>7} | {'Related':>7} | {'Import':>7} | {'Semantic':>7}")
    print("-"*100)
    
    for rank, (section, scores) in enumerate(top_n, 1):
        breakdown = scores.get('score_breakdown', {})
        intent_score = breakdown.get('intent_entity_score', 0.0)
        entity_score = breakdown.get('entity_match_score', 0.0)
        related_score = breakdown.get('related_entity_score', 0.0)
        importance = breakdown.get('section_importance', 0.0)
        semantic = breakdown.get('semantic_score', 0.0)
        
        print(f"{rank:<4} | {section[:20]:<20} | {intent_score:7.2f} | {entity_score:7.2f} | "
              f"{related_score:7.2f} | {importance:7.2f} | {semantic:7.2f}")
    
    print("-"*100)
    
    if norm_info:
        print("\nNormalization Details:")
        print("   Formula: x' = (x - x_min) / (x_max - x_min)")
        print(f"   Graph Scores:  min={norm_info['graph_min']:.3f}, max={norm_info['graph_max']:.3f}")
        print(f"   Vector Scores: min={norm_info['vector_min']:.3f}, max={norm_info['vector_max']:.3f}")
    
    print("\nScoring System Explanation:")
    print("1. Graph-based Scoring Components:")
    print("   - Intent Path Score (weight: 2.0): Relevance through intent→entity→section paths")
    print("   - Entity Match Score (weight: 1.5): Direct matches of query entities")
    print("   - Related Entity Score (weight: 1.0): Matches of intent-related entities")
    print("   - Section Importance (weight: 0.5): Section's centrality in knowledge graph")
    print("   - Semantic Score (weight: 1.0): Text-based relevance matching")
    print("\n2. Vector-based Score:")
    print("   - Cosine similarity between query and section embeddings")
    print("   - Captures semantic similarity beyond exact matches")
    print("\n3. Final Ranking:")
    print("   - Unified Score = (Normalized_Graph + Normalized_Vector) / 2")
    print("   - Combines structured knowledge with semantic understanding")
    
    # Show text previews
    print("\nTop Section Previews:")
    for rank, (section, scores) in enumerate(top_n, 1):
        print(f"\nRank {rank}: {section}")
        preview = scores.get('text', '')[:200]
        print(f"Score Breakdown:")
        print(f"- Graph Score: {scores.get('raw_graph_score', 0.0):.2f}")
        print(f"- Vector Score: {scores.get('raw_vector_score', 0.0):.2f}")
        print(f"Preview: {preview}...")
    
    return top_n
    
    # Show section previews
    for rank, (section, scores) in enumerate(top_n, 1):
        print(f"\nRank {rank}: {section}")
        print(f"   Text Preview: {scores.get('text','')[:200]}...")
    
    return top_n


# =============================================================================
# STEP 7: LOAD LLM MODEL (Qwen 2.5)
# =============================================================================

def load_qwen_model():
    """Load and cache Qwen 2.5-1.5B-Instruct model"""
    global _model_cache
    
    if _model_cache["tokenizer"] and _model_cache["model"]:
        return _model_cache["tokenizer"], _model_cache["model"]
    
    print("\nLoading Qwen 2.5-1.5B-Instruct model...")
    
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
        
        print("Model loaded!")
        return tokenizer, model
    
    except Exception as e:
        print(f"Model loading failed: {e}")
        return None, None


# =============================================================================
# STEP 8: GENERATE ANSWER
# =============================================================================

def generate_answer(query: str, top_n_sections: List) -> str:
    """Generate answer using Top N sections as context"""
    
    # Create context from top N sections
    context_parts = []
    for i, (section, scores) in enumerate(top_n_sections, 1):
        text = scores['text'][:800]  # Use more context for better answers
        context_parts.append(f"[{section}]\n{text}")
    
    context = "\n\n".join(context_parts)
    
    # Create focused prompt with strict instructions
    query_lower = query.lower()
    
    if "symptom" in query_lower:
        instruction = "List ONLY the symptoms mentioned in the context. Nothing else."
    elif "cause" in query_lower:
        instruction = "Explain ONLY the causes mentioned in the context. Nothing else."
    elif "treatment" in query_lower:
        instruction = "Describe ONLY the treatments in the context. Nothing else."
    elif "type" in query_lower:
        instruction = "List ONLY the types mentioned in the context. Do not invent examples."
    elif "method" in query_lower or "algorithm" in query_lower:
        instruction = "Describe ONLY the methodology in the context. Nothing else."
    else:
        instruction = "Answer using ONLY information from the context. Do not add anything."
    
    prompt = f"""You are a precise assistant. Answer based ONLY on the context provided below.

CONTEXT:
{context}

QUESTION: {query}

INSTRUCTIONS: {instruction}
Do not add information not in the context. Keep answer under 30 words.

ANSWER:"""
    
    # Load model
    tokenizer, model = load_qwen_model()
    
    if not tokenizer or not model:
        return "Model unavailable."
    
    # Generate
    print("\nGenerating answer...")
    inputs = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=1024)
    inputs = {k: v.to(model.device) for k, v in inputs.items()}
    
    with torch.no_grad():
        output = model.generate(
            **inputs,
            max_new_tokens=50,  # Reduced for more focused answers
            temperature=0.05,  # Very low to prevent hallucination
            do_sample=True,
            top_p=0.85,
            pad_token_id=tokenizer.eos_token_id,
            eos_token_id=tokenizer.eos_token_id,
            repetition_penalty=1.2  # Prevent repetition
        )
    
    full_response = tokenizer.decode(output[0], skip_special_tokens=True)
    
    # Extract answer
    if "ANSWER:" in full_response:
        answer = full_response.split("ANSWER:")[-1].strip()
    elif "Answer:" in full_response:
        answer = full_response.split("Answer:")[-1].strip()
    else:
        answer = full_response.replace(prompt, "").strip()
    
    # Remove common artifacts and hallucinations
    stop_phrases = [
        "Question:", "Context:", "CONTEXT:", "INSTRUCTIONS:", "QUESTION:",
        "Human:", "Assistant:", "Based on", "According to",
        "However,", "Therefore,", "In conclusion,",
        "Human resources", "management", "recruitment", "training",  # Common hallucinations
        "Examples include:", "Some examples", "For example",
        "These are", "The text mentions"
    ]
    
    for phrase in stop_phrases:
        if phrase in answer:
            parts = answer.split(phrase)
            # Keep the part before the artifact
            answer = parts[0].strip()
    
    # For symptom/type/list questions, keep only the first complete part
    if any(word in query_lower for word in ["symptom", "type", "list", "what are"]):
        # Take only first line or first complete list
        lines = answer.split('\n')
        first_line = lines[0].strip()
        
        # If first line looks like a list, use it
        if ',' in first_line and len(first_line) < 150:
            answer = first_line
        elif '. ' in answer:
            # Take first sentence if it's a list
            first_sent = answer.split('. ')[0].strip()
            if ',' in first_sent or any(word in first_sent.lower() for word in ['fatigue', 'weight', 'pain', 'cough', 'fever']):
                answer = first_sent + '.'
    
    # Remove any text after these phrases (they indicate model is adding extra info)
    cut_phrases = [
        "The given text", "The text", "The context", "However", "Although",
        "These are", "This is", "According to", "In this", "Some general"
    ]
    for phrase in cut_phrases:
        if phrase in answer:
            # Keep only the part before these phrases
            parts = answer.split(phrase)
            if parts[0].strip():
                answer = parts[0].strip()
                # Ensure it ends properly
                if not answer.endswith('.'):
                    answer += '.'
            break
    
    # Remove any text after common ending phrases
    end_markers = [" etc.", " etc", " and more"]
    for marker in end_markers:
        if marker in answer:
            idx = answer.index(marker)
            answer = answer[:idx + len(marker)]
            break
    
    # Remove duplicate sentences and clean
    sentences = [s.strip() for s in answer.split('.') if s.strip()]
    unique = []
    seen = set()
    for sent in sentences:
        clean = sent.lower().strip()
        # Skip duplicates, bullets, or very short fragments
        if clean and clean not in seen and len(clean) > 10:
            # Check if sentence contains actual content from context
            if any(word in clean for word in ['cancer', 'lung', 'symptom', 'detect', 'treatment', 'method', 'algorithm', 'patient']):
                unique.append(sent)
                seen.add(clean)
    
    if unique:
        answer = '. '.join(unique)
        if answer and not answer.endswith('.'):
            answer += '.'
    
    # Final cleanup: Remove incomplete sentences at the end
    if answer.endswith(('1.', '2.', '3.', 'include:', ':')):
        answer = answer.rsplit('.', 1)[0] + '.' if '.' in answer else answer
    
    # If answer is too short or looks wrong, provide fallback
    if len(answer.strip()) < 15 or not any(char.isalpha() for char in answer):
        answer = "The specific information is not clearly stated in the research paper context."
    
    return answer


# =============================================================================
# STEP 9: MAIN HYBRID RAG PIPELINE
# =============================================================================

def hybrid_rag_query(
    question: str,
    json_path: str,
    neo4j_uri: str = "neo4j://127.0.0.1:7687",
    neo4j_user: str = "neo4j",
    neo4j_password: str = "12345678",
    top_n: int = 3
) -> str:
    """Complete Hybrid RAG Pipeline following Excel flow"""
    
    print("\n" + "="*70)
    print("HYBRID RAG SYSTEM - Graph + Vector Based")
    print("="*70)
    
    # Step 1: Extract Intent & Entities
    print("\nSTEP 1: Intent & Entity Extraction")
    intent, entities = extract_intent_and_entities(question)
    
    # Load data
    sections_data = load_json_data(json_path)
    
    # Step 2: Graph-Based Retrieval
    print("\nSTEP 2: Graph-Based Retrieval (Neo4j)")
    neo = Neo4jConnector(neo4j_uri, neo4j_user, neo4j_password)
    graph_scores = neo.create_cypher_query_and_retrieve(intent, entities, sections_data)
    neo.close()
    print(f"Graph retrieval complete: {len(graph_scores)} sections scored")
    
    # Step 3: Vector-Based Retrieval
    print("\nSTEP 3: Vector-Based Retrieval (ChromaDB + BGE)")
    collection = setup_chromadb(json_path)
    vector_scores = vector_based_retrieval(question, collection, n_results=10)
    print(f"Vector retrieval complete: {len(vector_scores)} sections scored")
    
    # Step 4: Normalize & Unify Scores
    print("\nSTEP 4: Normalizing & Unifying Scores")
    sorted_results, norm_info = normalize_and_unify_scores(graph_scores, vector_scores)
    print(f"Unified scoring complete: {len(sorted_results)} total sections")
    
    # Step 5: Pick Top N
    print(f"\nSTEP 5: Selecting Top {top_n} Sections")
    top_n_sections = pick_top_n(sorted_results, n=top_n, norm_info=norm_info)
    
    # Step 6: Generate Answer
    print("\nSTEP 6: Generating Answer with LLM")
    answer = generate_answer(question, top_n_sections)
    
    # Display Final Result
    print("\n" + "="*70)
    print("QUESTION:")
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
    
    # Get question from user
    question = input("\nEnter your question about lung cancer: ").strip()
    if not question:
        question = "What are the symptoms of lung cancer?"
    
    # Run hybrid RAG
    hybrid_rag_query(
        question=question,
        json_path=json_path,
        top_n=3
    )
    
    print("\nHybrid RAG system complete!")
    print("This system combined Graph + Vector scores for better results!")
