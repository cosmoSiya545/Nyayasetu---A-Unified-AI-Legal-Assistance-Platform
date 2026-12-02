"""NyayaSetu as a LangChain chain (LangChain-core: Runnables + a custom Retriever).

The chain composes the SAME stage functions as the plain pipeline, so answers do not change:

    prepare -> RunnableBranch( direct source-first route | retrieve -> generate -> verify )

Use it by starting the model service with:  $env:ORCHESTRATOR = "langchain"
Install:  pip install langchain-core
"""
from typing import List

from langchain_core.callbacks import CallbackManagerForRetrieverRun
from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever
from langchain_core.runnables import RunnableBranch, RunnableLambda

import pipeline as P


class NyayaSetuRetriever(BaseRetriever):
    """LangChain retriever over the hybrid (dense + BM25 + reranker) retrieval for one domain."""
    domain: str = "general_rights"
    k: int = 4

    def _get_relevant_documents(self, query: str, *, run_manager: CallbackManagerForRetrieverRun = None) -> List[Document]:
        chunks = P._hybrid_retrieve(query, self.domain, k=self.k)
        return [Document(page_content=c["text"],
                         metadata={"source": c.get("source"), "section": c.get("section"),
                                   "source_url": c.get("source_url"), "domain": c.get("domain"),
                                   "chunk_id": c.get("chunk_id")})
                for c in chunks]


def _docs_to_chunks(docs: List[Document]):
    return [{"text": d.page_content, "source": d.metadata.get("source"), "section": d.metadata.get("section"),
             "source_url": d.metadata.get("source_url"), "domain": d.metadata.get("domain"),
             "chunk_id": d.metadata.get("chunk_id")} for d in docs]


def _retrieve_and_answer(state):
    retriever = NyayaSetuRetriever(domain=state["domain"], k=2 if state["complexity"] == "simple" else 4)
    docs = retriever.invoke(state["query_en"])
    return P._stage_generate_verify(state, _docs_to_chunks(docs))


def build_chain():
    prepare = RunnableLambda(lambda x: P._stage_prepare(x["query"], x.get("language", "en"), x.get("max_retries", 0)))

    def with_direct(state):
        direct = P._stage_direct(state)
        return {"state": state, "direct": direct}

    route = RunnableLambda(with_direct)
    branch = RunnableBranch(
        (lambda x: x["direct"] is not None, RunnableLambda(lambda x: x["direct"])),
        RunnableLambda(lambda x: _retrieve_and_answer(x["state"])),
    )
    return prepare | route | branch


_CHAIN = None


def run(query, language="en", max_retries=0):
    global _CHAIN
    if _CHAIN is None:
        _CHAIN = build_chain()
    return _CHAIN.invoke({"query": query, "language": language, "max_retries": max_retries})
