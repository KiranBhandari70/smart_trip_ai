from rag.embeddings.embedder import Embedder
from rag.embeddings.vector_store import VectorStore


class Retriever:

    def __init__(self):

        self.embedder = Embedder()
        self.vector_store = VectorStore()

    def search(self, query, k=5):

        embedding = self.embedder.embed(query)

        results = self.vector_store.search(
            embedding=embedding,
            k=k
        )

        return results