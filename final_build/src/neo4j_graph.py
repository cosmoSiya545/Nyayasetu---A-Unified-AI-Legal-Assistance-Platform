"""Optional Neo4j backend for the NyayaSetu knowledge graph (same graph as legal_graph.py).

Setup (once):
  1. Install Neo4j Desktop (or Community Server) and Java 17+, create a database, note the password.
  2. ..\\venv\\Scripts\\python.exe -m pip install neo4j
  3. $env:NEO4J_PASSWORD = "<your password>"        (optional: NEO4J_URI, NEO4J_USER)
  4. ..\\venv\\Scripts\\python.exe neo4j_graph.py load        # builds the graph from the corpus and loads it
  5. Start the model service with  $env:GRAPH_BACKEND = "neo4j"   (falls back to the NetworkX graph if Neo4j is down)

Demo queries for the Neo4j Browser:
  MATCH (a:Act)-[:HAS_SECTION]->(s:Section) RETURN a, s LIMIT 50
  MATCH (s:Section {act:'RTI Act 2005 (Amended)', number:'7'})-[:REFERS_TO]-(t:Section) RETURN s, t
  MATCH (d:Domain)-[:ROUTES_TO]->(p:Portal) RETURN d, p
"""
import json
import os
import sys

URI = os.environ.get("NEO4J_URI", "bolt://localhost:7687")
USER = os.environ.get("NEO4J_USER", "neo4j")
PASSWORD = os.environ.get("NEO4J_PASSWORD", "")


def connect(uri=URI, user=USER, password=PASSWORD):
    """Return a verified Neo4j driver, or None if the driver/server is unavailable."""
    try:
        from neo4j import GraphDatabase
        driver = GraphDatabase.driver(uri, auth=(user, password))
        driver.verify_connectivity()
        return driver
    except Exception as error:
        print(f"[WARN] Neo4j unavailable ({error}).")
        return None


_NODE_LABEL = {"Domain": "Domain", "Act": "Act", "Section": "Section", "Portal": "Portal"}
_REL_QUERY = {
    "GOVERNED_BY": "MATCH (a {id:$src}),(b {id:$dst}) MERGE (a)-[:GOVERNED_BY]->(b)",
    "HAS_SECTION": "MATCH (a {id:$src}),(b {id:$dst}) MERGE (a)-[:HAS_SECTION]->(b)",
    "REFERS_TO": "MATCH (a {id:$src}),(b {id:$dst}) MERGE (a)-[:REFERS_TO]->(b)",
    "ROUTES_TO": "MATCH (a {id:$src}),(b {id:$dst}) MERGE (a)-[:ROUTES_TO]->(b)",
}


def load_graph(driver, g):
    """Write a NetworkX graph (from legal_graph.build_graph) into Neo4j. Safe to run again."""
    with driver.session() as session:
        session.run("MATCH (n) DETACH DELETE n")
        for node, data in g.nodes(data=True):
            label = _NODE_LABEL[data["kind"]]
            props = {k: v for k, v in data.items() if k != "kind"}
            session.run(f"MERGE (n:{label} {{id:$id}}) SET n += $props", id=node, props=props)
        for src, dst, data in g.edges(data=True):
            session.run(_REL_QUERY[data["rel"]], src=src, dst=dst)
    return g.number_of_nodes(), g.number_of_edges()


_RELATED = """
MATCH (s:Section {act:$act, number:$number})-[:REFERS_TO]-(t:Section)
WHERE t.title <> '' AND NOT t.number IN ['1','2']
RETURN t.number AS number, t.title AS title, t.url AS url, count(*) AS weight
ORDER BY weight DESC, toInteger(number)
LIMIT $limit
"""


def related_sections(driver, act, number, limit=4):
    with driver.session() as session:
        rows = session.run(_RELATED, act=act, number=str(number), limit=limit)
        return [{"section": r["number"], "title": r["title"], "url": r["url"]} for r in rows]


if __name__ == "__main__":
    import legal_graph
    here = os.path.dirname(os.path.abspath(__file__))
    meta = os.environ.get("CHUNKS", os.path.join(here, "..", "models", "chunk_metadata.jsonl"))
    cmd = sys.argv[1] if len(sys.argv) > 1 else "load"
    driver = connect()
    if driver is None:
        sys.exit("Could not connect to Neo4j. Is it running, and is NEO4J_PASSWORD set?")
    if cmd == "load":
        g = legal_graph.build_graph([json.loads(l) for l in open(meta, encoding="utf-8")])
        print("Loaded nodes/edges:", load_graph(driver, g))
    elif cmd == "show":
        for r in related_sections(driver, sys.argv[2], sys.argv[3]):
            print(f"  Section {r['section']}: {r['title']}")
