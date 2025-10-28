from neo4j import GraphDatabase

def test_neo4j_queries():
    uri = "neo4j://localhost:7687"
    user = "neo4j"
    password = "12345678"
    
    driver = GraphDatabase.driver(uri, auth=(user, password))
    
    try:
        with driver.session() as session:
            # Test Query 1: Find sections related to diagnosis intent through entities
            print("\nQuery 1: Sections related to diagnosis intent:")
            results = session.run("""
                MATCH (i:Intent {name: 'diagnosis'})
                MATCH (s:Section)-[:HAS_ENTITY]->(e:Entity)<-[:RELATES_TO]-(i)
                WITH s, count(DISTINCT e) as entity_matches
                RETURN s.name as section_name, entity_matches
            """)
            for record in results:
                print(f"Section: {record['section_name']}, Matches: {record['entity_matches']}")
            
            # Test Query 2: Find diagnostic-related entities
            print("\nQuery 2: Diagnostic-related entities:")
            results = session.run("""
                MATCH (i:Intent {name: 'diagnosis'})-[:RELATES_TO]->(e:Entity)
                RETURN e.name as entity_name
            """)
            for record in results:
                print(f"Entity: {record['entity_name']}")
            
            # Test Query 3: Find sections with diagnostic terms in title
            print("\nQuery 3: Sections with diagnostic terms in title:")
            results = session.run("""
                MATCH (s:Section)
                WHERE toLower(s.name) CONTAINS 'diagnos'
                   OR toLower(s.name) CONTAINS 'detect'
                RETURN s.name as section_name
            """)
            for record in results:
                print(f"Section: {record['section_name']}")
            
            # Test Query 4: Show all intents and their entity relationships
            print("\nQuery 4: All intents and their entities:")
            results = session.run("""
                MATCH (i:Intent)-[:RELATES_TO]->(e:Entity)
                RETURN i.name as intent, collect(e.name) as entities
            """)
            for record in results:
                print(f"\nIntent: {record['intent']}")
                print(f"Entities: {', '.join(record['entities'])}")
    
    finally:
        driver.close()

if __name__ == "__main__":
    test_neo4j_queries()