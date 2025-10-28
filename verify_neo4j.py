from neo4j import GraphDatabase

def verify_neo4j():
    uri = "neo4j://localhost:7687"
    user = "neo4j"
    password = "12345678"
    
    driver = GraphDatabase.driver(uri, auth=(user, password))
    
    try:
        with driver.session() as session:
            # Count sections
            sections = session.run("MATCH (s:Section) RETURN count(s) as count").single()["count"]
            print(f"Number of sections: {sections}")
            
            # Count entities
            entities = session.run("MATCH (e:Entity) RETURN count(e) as count").single()["count"]
            print(f"Number of entities: {entities}")
            
            # Count intents
            intents = session.run("MATCH (i:Intent) RETURN count(i) as count").single()["count"]
            print(f"Number of intents: {intents}")
            
            # Count relationships
            relationships = session.run("""
                MATCH ()-[r]->() 
                RETURN type(r) as type, count(r) as count
            """).data()
            print("\nRelationships:")
            for rel in relationships:
                print(f"{rel['type']}: {rel['count']}")
            
            # Sample of sections and their entities
            print("\nSample of sections and their entities:")
            results = session.run("""
                MATCH (s:Section)-[r:HAS_ENTITY]->(e:Entity)
                RETURN s.name as section, collect(e.name) as entities
                LIMIT 3
            """).data()
            for result in results:
                print(f"\nSection: {result['section']}")
                print(f"Entities: {', '.join(result['entities'])}")
            
    finally:
        driver.close()

if __name__ == "__main__":
    verify_neo4j()