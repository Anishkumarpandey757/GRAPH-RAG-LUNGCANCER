import json
from neo4j import GraphDatabase

def load_json_data(json_path):
    """Load the lung cancer research paper JSON"""
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data.get("Sections", {})

class Neo4jInitializer:
    def __init__(self, uri, user, password):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
    
    def close(self):
        self.driver.close()
    
    def clear_database(self):
        """Clear all nodes and relationships"""
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")
    
    def create_constraints(self):
        """Create necessary constraints"""
        with self.driver.session() as session:
            # Create constraints if they don't exist
            try:
                session.run("CREATE CONSTRAINT section_name IF NOT EXISTS FOR (s:Section) REQUIRE s.name IS UNIQUE")
                session.run("CREATE CONSTRAINT entity_name IF NOT EXISTS FOR (e:Entity) REQUIRE e.name IS UNIQUE")
                session.run("CREATE CONSTRAINT intent_name IF NOT EXISTS FOR (i:Intent) REQUIRE i.name IS UNIQUE")
            except Exception as e:
                print(f"Constraint creation error (might already exist): {e}")
    
    def create_section_node(self, section_name, section_data):
        """Create a section node with its text and entities"""
        with self.driver.session() as session:
            # Create section node
            session.run("""
                MERGE (s:Section {name: $name})
                SET s.text = $text
            """, name=section_name, text=str(section_data.get('text', section_data.get('Text', ''))))
            
            # Process entities if they exist
            entities = section_data.get('entities', {})
            for category, items in entities.items():
                if isinstance(items, list):
                    for item in items:
                        # Create entity node and relationship
                        session.run("""
                            MERGE (e:Entity {name: $entity_name})
                            SET e.category = $category
                            WITH e
                            MATCH (s:Section {name: $section_name})
                            MERGE (s)-[:HAS_ENTITY]->(e)
                        """, entity_name=str(item), category=category, section_name=section_name)
    
    def create_intent_nodes(self):
        """Create predefined intent nodes"""
        intents = [
            "symptoms", "causes", "treatment", "diagnosis", 
            "prevention", "methodology", "results", "general"
        ]
        with self.driver.session() as session:
            for intent in intents:
                session.run("""
                    MERGE (i:Intent {name: $name})
                """, name=intent)
    
    def create_intent_entity_relationships(self):
        """Create relationships between intents and relevant entities"""
        intent_entity_mapping = {
            "symptoms": ["fatigue", "cough", "pain", "fever", "weight loss"],
            "causes": ["smoking", "air pollution", "genetic risk"],
            "treatment": ["therapy", "surgery", "medication"],
            "diagnosis": ["CT scan", "MRI", "X-ray", "PET scan"],
            "prevention": ["quit smoking", "avoid pollution"],
            "methodology": ["machine learning", "deep learning", "neural network"],
            "results": ["accuracy", "performance", "prediction"]
        }
        
        with self.driver.session() as session:
            for intent, entities in intent_entity_mapping.items():
                for entity in entities:
                    session.run("""
                        MATCH (i:Intent {name: $intent})
                        MERGE (e:Entity {name: $entity})
                        MERGE (i)-[:RELATES_TO]->(e)
                    """, intent=intent, entity=entity)

def main():
    # Neo4j connection details
    uri = "neo4j://localhost:7687"
    user = "neo4j"
    password = "12345678"
    json_path = "lung_cancer_fixed.json"
    
    # Initialize Neo4j
    neo4j = Neo4jInitializer(uri, user, password)
    
    try:
        print("Clearing existing database...")
        neo4j.clear_database()
        
        print("Creating constraints...")
        neo4j.create_constraints()
        
        print("Creating intent nodes...")
        neo4j.create_intent_nodes()
        
        print("Loading JSON data...")
        sections = load_json_data(json_path)
        
        print("Creating section nodes and relationships...")
        for section_name, section_data in sections.items():
            print(f"Processing section: {section_name}")
            neo4j.create_section_node(section_name, section_data)
        
        print("Creating intent-entity relationships...")
        neo4j.create_intent_entity_relationships()
        
        print("Neo4j database initialized successfully!")
        
    except Exception as e:
        print(f"Error initializing Neo4j: {e}")
    
    finally:
        neo4j.close()

if __name__ == "__main__":
    main()