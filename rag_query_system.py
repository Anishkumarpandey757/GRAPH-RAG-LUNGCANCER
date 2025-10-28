
from chromadb import Client
from chromadb.config import Settings
from neo4j import GraphDatabase
from transformers import AutoTokenizer, AutoModelForCausalLM
import torch
import json
import re
import numpy as np
from sklearn.preprocessing import MinMaxScaler

# Global model cache to avoid reloading
_model_cache = {"tokenizer": None, "model": None}

# === 1. Initialize ChromaDB ===
def load_into_chromadb(json_path):
    chroma_client = Client(Settings(
        is_persistent=True,
        persist_directory="./chroma"
    ))
    collection = chroma_client.get_or_create_collection(name="lung_cancer_paper")

    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # Handle nested JSON structure
    sections = data.get("Sections", {})
    
    for section_name, section_data in sections.items():
        # Extract text from different possible locations
        text = ""
        if isinstance(section_data, dict):
            text = section_data.get("text", section_data.get("Text", ""))
        
        if text and text.strip():  # Only add non-empty text
            try:
                collection.add(
                    documents=[text],
                    metadatas=[{"section": section_name}],
                    ids=[section_name]
                )
            except Exception as e:
                print(f"Warning: Could not add section {section_name}: {e}")

    return collection


# === 2. Entity Extraction from User Query ===
def extract_entities_from_query(query):
    """Extract key medical/ML entities from the user query"""
    # Simple keyword extraction - can be enhanced with NER
    keywords = []
    
    # Medical terms
    medical_terms = ['cancer', 'lung', 'tumor', 'symptom', 'treatment', 'diagnostic', 
                     'sclc', 'nsclc', 'malignant', 'benign', 'smoking', 'ct scan', 
                     'mri', 'pet', 'stage', 'detection']
    
    # ML terms
    ml_terms = ['svm', 'ann', 'random forest', 'neural network', 'machine learning',
                'mlr', 'regression', 'classification', 'accuracy', 'model', 'algorithm']
    
    query_lower = query.lower()
    
    for term in medical_terms + ml_terms:
        if term in query_lower:
            keywords.append(term)
    
    # Also extract question words to understand intent
    if any(word in query_lower for word in ['what', 'which', 'how many', 'compare']):
        keywords.append('definition_query')
    
    return keywords if keywords else ['lung cancer']


# === 3. Query Neo4j Graph Database ===
class Neo4jConnector:
    def __init__(self, uri, user, password):
        try:
            self.driver = GraphDatabase.driver(uri, auth=(user, password))
            self.connected = True
        except Exception as e:
            print(f"⚠️ Neo4j connection failed: {e}")
            self.connected = False

    def close(self):
        if self.connected:
            self.driver.close()

    def query_entities_by_keywords(self, keywords):
        """Query graph using extracted keywords"""
        if not self.connected:
            return "Graph database not available."
        
        graph_context = []
        
        with self.driver.session() as session:
            for keyword in keywords[:5]:  # Limit to top 5 keywords
                query = """
                MATCH (s:Section)-[:HAS_ENTITY]->(e:Entity)
                WHERE toLower(e.name) CONTAINS toLower($keyword)
                RETURN s.name AS section, e.name AS entity, e.type AS type
                LIMIT 10
                """
                result = session.run(query, keyword=keyword)
                for record in result:
                    graph_context.append(f"{record['entity']} ({record['type']})")
        
        return list(set(graph_context))  # Remove duplicates


# === 4. Graph to Text Conversion ===
def graph_to_text(graph_entities):
    """Convert graph entities to readable text context"""
    if not graph_entities or graph_entities == "Graph database not available.":
        return "No graph insights available."
    
    if isinstance(graph_entities, list) and len(graph_entities) > 0:
        return "Relevant entities: " + ", ".join(graph_entities[:10])
    
    return str(graph_entities)


# === 5. Lightweight Model Loading (Optimized) ===
def load_qwen_model_lightweight():
    """Load a smaller, faster model for quick inference"""
    global _model_cache
    
    # Return cached model if available
    if _model_cache["tokenizer"] is not None and _model_cache["model"] is not None:
        print("✅ Using cached model")
        return _model_cache["tokenizer"], _model_cache["model"]
    
    print("🔄 Loading Qwen model (first time only)...")
    
    # Use smaller model or quantized version for faster inference
    model_name = "Qwen/Qwen2.5-1.5B-Instruct"  # Much smaller and faster!
    
    try:
        tokenizer = AutoTokenizer.from_pretrained(model_name)
        model = AutoModelForCausalLM.from_pretrained(
            model_name,
            dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
            device_map="auto",
            low_cpu_mem_usage=True
        )
        
        # Cache the model
        _model_cache["tokenizer"] = tokenizer
        _model_cache["model"] = model
        
        print("✅ Model loaded and cached successfully!")
        return tokenizer, model
    
    except Exception as e:
        print(f"❌ Error loading model: {e}")
        print("💡 Falling back to text generation pipeline...")
        return None, None


# === 6. Prompt Context Matching ===
def create_prompt_context(query, chroma_context, graph_text):
    """Create optimized prompt with matched context"""
    
    prompt = f"""You are a medical research assistant. Answer the question based on the provided context.

Context from research paper:
{chroma_context}

Related medical/ML concepts:
{graph_text}

Question: {query}

Provide a clear, concise answer based only on the context above:"""
    
    return prompt


# === 7. Main RAG Pipeline (Optimized Flow) ===
def rag_query_optimized(question, json_path, uri="neo4j://127.0.0.1:7687", user="neo4j", password="12345678"):
    """
    Optimized RAG Flow:
    User Query → Entity Extraction + Embedding → Graph Query → Graph to Text → 
    Prompt Context Matching → LLM → Generated Answer
    """
    
    print("\n" + "="*70)
    print("🚀 RAG SYSTEM - OPTIMIZED PIPELINE")
    print("="*70)
    
    # Step 1: Entity Extraction from Query
    print("\n🔄 Step 1: Extracting entities from query...")
    entities = extract_entities_from_query(question)
    print(f"✅ Extracted entities: {', '.join(entities)}")
    
    # Step 2: Embedding + ChromaDB Retrieval
    print("\n🔄 Step 2: Retrieving relevant context from ChromaDB...")
    collection = load_into_chromadb(json_path)
    results = collection.query(query_texts=[question], n_results=2)  # Reduced for speed
    chroma_context = " ".join(results["documents"][0])[:1500]  # Limit context size
    print(f"✅ Retrieved context ({len(chroma_context)} chars)")
    
    # Step 3: Graph Query using Entities
    print("\n🔄 Step 3: Querying knowledge graph...")
    neo = Neo4jConnector(uri, user, password)
    graph_entities = neo.query_entities_by_keywords(entities)
    neo.close()
    print(f"✅ Found {len(graph_entities) if isinstance(graph_entities, list) else 0} related entities")
    
    # Step 4: Graph to Text
    print("\n🔄 Step 4: Converting graph data to text...")
    graph_text = graph_to_text(graph_entities)
    print(f"✅ Graph insights prepared")
    
    # Step 5: Prompt Context Matching
    print("\n🔄 Step 5: Creating optimized prompt...")
    prompt = create_prompt_context(question, chroma_context, graph_text)
    print(f"✅ Prompt created ({len(prompt)} chars)")
    
    # Step 6: LLM Generation
    print("\n🔄 Step 6: Generating answer with Qwen 2.5...")
    tokenizer, model = load_qwen_model_lightweight()
    
    if tokenizer and model:
        inputs = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=1024)
        inputs = {k: v.to(model.device) for k, v in inputs.items()}
        
        print("🤖 Generating (should take 10-30 seconds)...")
        
        with torch.no_grad():  # Faster inference
            output = model.generate(
                **inputs,
                max_new_tokens=200,  # Shorter for speed
                temperature=0.7,
                do_sample=True,
                top_p=0.9,
                pad_token_id=tokenizer.eos_token_id
            )
        
        full_response = tokenizer.decode(output[0], skip_special_tokens=True)
        
        # Extract answer
        if "Provide a clear, concise answer" in full_response:
            answer = full_response.split("Provide a clear, concise answer")[-1].strip()
            answer = answer.replace("based only on the context above:", "").strip()
        else:
            answer = full_response
    else:
        answer = f"Model unavailable. Based on context: {chroma_context[:300]}..."
    
    # Step 7: Display Result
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

# === 8. Example usage ===
if __name__ == "__main__":
    json_path = "lung_cancer_fixed.json"
    
    print("\n" + "="*70)
    print("🏥 LUNG CANCER RESEARCH PAPER - RAG Q&A SYSTEM")
    print("="*70)
    print("\nArchitecture Flow:")
    print("User Query → Entity Extraction + Embedding → Graph Query →")
    print("Graph to Text → Prompt Context Matching → LLM (Qwen 2.5) → Answer")
    print("="*70)
    
    question = input("\n🔍 Ask a question about the paper: ")
    
    if question.strip():
        rag_query_optimized(question, json_path)
    else:
        print("❌ No question provided!")

