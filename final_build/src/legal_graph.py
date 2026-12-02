"""Legal knowledge graph for NyayaSetu (NetworkX; no server needed).

Nodes:  Domain, Act, Section, Portal
Edges:  Domain -GOVERNED_BY-> Act        Act -HAS_SECTION-> Section
        Section -REFERS_TO-> Section     (cross-references found in the official text, e.g. "section 19")
        Domain -ROUTES_TO-> Portal       (where the user should go next)

Used to show "Related provisions" next to a cited section, and as a structured view of the corpus.

Build once (reads models/chunk_metadata.jsonl):   python legal_graph.py build
Inspect a section:                                  python legal_graph.py show "RTI Act 2005 (Amended)" 7
"""
import json
import os
import re
import sys

import networkx as nx

FOCUS_ACTS = {
    "tenant": "Maharashtra Rent Control Act 1999",
    "consumer": "Consumer Protection Act 2019",
    "harassment": "POSH Act 2013",
    "rti": "RTI Act 2005 (Amended)",
}
PORTALS = {
    "rti": [("RTI Online", "https://rtionline.gov.in/")],
    "consumer": [("e-Daakhil", "https://edaakhil.nic.in/"), ("National Consumer Helpline", "https://consumerhelpline.gov.in/")],
    "harassment": [("SHe-Box", "https://shebox.wcd.gov.in/")],
    "tenant": [("Maharashtra Rent Control portal", "https://rentcontrolact.maharashtra.gov.in/1021/Contact-Us"),
               ("Maharashtra State Legal Services Authority", "https://legalservices.maharashtra.gov.in/")],
}
_SECTION_REF = re.compile(r"\bsections?\s+(\d{1,3}[A-Z]?)(?:\s*(?:,|and|or|to)\s*(\d{1,3}[A-Z]?))*", re.I)
_NUM = re.compile(r"\d{1,3}[A-Z]?")


def _section_number(label):
    m = re.match(r"\s*(\d{1,3}[A-Z]?)\b", str(label or ""))
    return m.group(1) if m else None


def _title(label, text):
    """Section heading: from the section label ("7. Disposal of request.") or the first lines of the text."""
    cand = re.sub(r"^\s*\d{1,3}[A-Z]?[.,]?\s*", "", str(label or "")).strip()
    if not cand:
        body = re.sub(r"^\s*\d{1,3}[A-Z]?[.,]?\s*", "", str(text or ""), count=1)
        m = re.match(r"([^\n]*(?:\n[^\n]*){0,2}?[^.\n]*\.)", body)
        cand = " ".join(m.group(1).split()) if m else ""
    cand = cand.split("\u2014")[0].strip()
    cand = re.sub(r"(?:\s*\.)+\s*$", "", cand).strip()
    if not cand or len(cand) > 90 or cand[0] in "(\u2018\u201c\"'" or " means" in cand or not cand[0].isalpha():
        return ""
    return cand


def build_graph(chunks):
    g = nx.MultiDiGraph()
    for domain, act in FOCUS_ACTS.items():
        g.add_node(f"domain:{domain}", kind="Domain", label=domain)
        g.add_node(f"act:{act}", kind="Act", label=act)
        g.add_edge(f"domain:{domain}", f"act:{act}", rel="GOVERNED_BY")
        for name, url in PORTALS.get(domain, []):
            g.add_node(f"portal:{name}", kind="Portal", label=name, url=url)
            g.add_edge(f"domain:{domain}", f"portal:{name}", rel="ROUTES_TO")

    acts = set(FOCUS_ACTS.values())
    by_act = {}
    for c in chunks:
        if c.get("source") not in acts:
            continue
        num = _section_number(c.get("section"))
        if not num:
            continue
        node = f"sec:{c['source']}|{num}"
        if node not in g:
            g.add_node(node, kind="Section", act=c["source"], number=num, title=_title(c.get("section"), c["text"]),
                       url=c.get("source_url", ""))
            g.add_edge(f"act:{c['source']}", node, rel="HAS_SECTION")
        if not g.nodes[node]["title"]:
            g.nodes[node]["title"] = _title(c.get("section"), c["text"])
        by_act.setdefault(c["source"], {}).setdefault(num, []).append(c["text"])

    for act, sections in by_act.items():
        for num, texts in sections.items():
            body = " ".join(texts)
            targets = set()
            for m in _SECTION_REF.finditer(body):
                targets.update(_NUM.findall(m.group(0)[len("section"):]))
            for t in targets:
                if t not in (num, "1") and f"sec:{act}|{t}" in g:
                    g.add_edge(f"sec:{act}|{num}", f"sec:{act}|{t}", rel="REFERS_TO")
    return g


def related_sections(g, act, number, limit=4):
    """Sections that this section refers to, or that refer to it (same Act), most connected first."""
    node = f"sec:{act}|{number}"
    if node not in g:
        return []
    found = {}
    for _, t, d in g.out_edges(node, data=True):
        if d.get("rel") == "REFERS_TO":
            found[t] = found.get(t, 0) + 1
    for s, _, d in g.in_edges(node, data=True):
        if d.get("rel") == "REFERS_TO":
            found[s] = found.get(s, 0) + 1
    found = {n: c for n, c in found.items()
             if g.nodes[n]["title"] and g.nodes[n]["number"] not in ("1", "2")}
    ranked = sorted(found, key=lambda n: (-found[n], int(re.match(r"\d+", g.nodes[n]["number"]).group())))
    return [{"section": g.nodes[n]["number"], "title": g.nodes[n]["title"], "url": g.nodes[n]["url"]} for n in ranked[:limit]]


def portals_for(g, domain):
    return [{"name": g.nodes[t]["label"], "url": g.nodes[t]["url"]}
            for _, t, d in g.out_edges(f"domain:{domain}", data=True) if d.get("rel") == "ROUTES_TO"]


def save_graph(g, path):
    nx.write_gml(nx.MultiDiGraph(g), path)


def load_graph(path):
    return nx.read_gml(path)


def stats(g):
    kinds = {}
    for _, d in g.nodes(data=True):
        kinds[d["kind"]] = kinds.get(d["kind"], 0) + 1
    rels = {}
    for _, _, d in g.edges(data=True):
        rels[d["rel"]] = rels.get(d["rel"], 0) + 1
    return kinds, rels


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    meta = os.environ.get("CHUNKS", os.path.join(here, "..", "models", "chunk_metadata.jsonl"))
    out = os.environ.get("GRAPH_OUT", os.path.join(here, "..", "models", "legal_graph.gml"))
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    chunks = [json.loads(l) for l in open(meta, encoding="utf-8")]
    g = build_graph(chunks)
    if cmd == "build":
        save_graph(g, out)
        print("Graph saved:", out)
        print("Nodes:", stats(g)[0]); print("Edges:", stats(g)[1])
    elif cmd == "show":
        act, num = sys.argv[2], sys.argv[3]
        for r in related_sections(g, act, num):
            print(f"  Section {r['section']}: {r['title']}")
