# vectorstores/chroma_store.py
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from langchain_community.vectorstores import Chroma, Qdrant
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.document_loaders import PyPDFLoader
from langchain.schema import Document


class Config:
    PDF_DIR: Path = Path("./data/pdfs")
    CHROMA_STORAGE: Path = Path("./.chroma_store")
    QDRANT_STORAGE: Path = Path("./.qdrant_store")
    EMBEDDING_MODEL: str = "sentence-transformers/all-mpnet-base-v2"
    MODEL_KWARGS: Dict[str, Any] = {"device": "cpu"}
    ENCODE_KWARGS: Dict[str, Any] = {"normalize_embeddings": False}
    VECTORSTORE_TYPE: str = "chroma"
    POLLING_INTERVAL: int = 10


class VectorStore(ABC):
    @abstractmethod
    def add_documents(self, documents: List[Document]) -> None: ...
    @abstractmethod
    def search_documents(self, query: str, k: int = 5) -> List[Dict[str, Any]]: ...
    @abstractmethod
    def get_all_contents(self, query: str, k: int = 5) -> List[Dict[str, Any]]: ...


class ChromaVectorStore(VectorStore):
    def __init__(self, config: Config, embeddings: HuggingFaceEmbeddings):
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(logging.INFO)
        self.config = config
        self.config.CHROMA_STORAGE.mkdir(parents=True, exist_ok=True)
        self.db = Chroma(
            embedding_function=embeddings,
            persist_directory=str(self.config.CHROMA_STORAGE),
        )

    def add_documents(self, documents: List[Document]) -> None:
        if not documents:
            return
        self.db.add_documents(documents)
        try:
            self.db.persist()
        except Exception:
            pass
        self.logger.info("Добавлено %d документов в Chroma", len(documents))

    def search_documents(self, query: str, k: int = 5) -> List[Dict[str, Any]]:
        results = self.db.similarity_search(query, k=max(1, k))
        return [{"content": doc.page_content, "metadata": dict(doc.metadata or {})} for doc in results]

    def get_all_contents(self, query: str, k: int = 5) -> List[Dict[str, Any]]:
        results = self.db.similarity_search_with_score(query, k=max(1, k))
        out: List[Dict[str, Any]] = []
        for doc, score in results:
            meta = dict(doc.metadata or {})
            out.append(
                {
                    "file_name": meta.get("source", "Неизвестно"),
                    "page_number": meta.get("page", "Неизвестно"),
                    "score": float(score) if score is not None else None,
                    "content": doc.page_content,
                    "metadata": meta,
                }
            )
        return out


class QdrantVectorStore(VectorStore):
    def __init__(self, config: Config, embeddings: HuggingFaceEmbeddings):
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(logging.INFO)
        self.config = config
        self.config.QDRANT_STORAGE.mkdir(parents=True, exist_ok=True)
        self.db = Qdrant.from_documents(
            documents=[Document(page_content="init", metadata={"source": "bootstrap"})],
            embedding=embeddings,
            path=str(self.config.QDRANT_STORAGE),
            collection_name="orion_local",
        )

    def add_documents(self, documents: List[Document]) -> None:
        if not documents:
            return
        self.db.add_documents(documents)
        self.logger.info("Добавлено %d документов в Qdrant", len(documents))

    def search_documents(self, query: str, k: int = 5) -> List[Dict[str, Any]]:
        results = self.db.similarity_search(query, k=max(1, k))
        return [{"content": doc.page_content, "metadata": dict(doc.metadata or {})} for doc in results]

    def get_all_contents(self, query: str, k: int = 5) -> List[Dict[str, Any]]:
        results = self.db.similarity_search_with_score(query, k=max(1, k))
        out: List[Dict[str, Any]] = []
        for doc, score in results:
            meta = dict(doc.metadata or {})
            out.append(
                {
                    "file_name": meta.get("source", "Неизвестно"),
                    "page_number": meta.get("page", "Неизвестно"),
                    "score": float(score) if score is not None else None,
                    "content": doc.page_content,
                    "metadata": meta,
                }
            )
        return out


class PDFProcessor:
    def __init__(self, config: Config):
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(logging.INFO)
        self.config.PDF_DIR.mkdir(parents=True, exist_ok=True)
        self.seen_files: Set[Path] = set()
        self.embeddings = HuggingFaceEmbeddings(
            model_name=self.config.EMBEDDING_MODEL,
            model_kwargs=self.config.MODEL_KWARGS,
            encode_kwargs=self.config.ENCODE_KWARGS,
        )
        if self.config.VECTORSTORE_TYPE.lower() == "chroma":
            self.vectorstore: VectorStore = ChromaVectorStore(self.config, self.embeddings)
        elif self.config.VECTORSTORE_TYPE.lower() == "qdrant":
            self.vectorstore = QdrantVectorStore(self.config, self.embeddings)
        else:
            raise ValueError(f"Неизвестная векторная БД: {self.config.VECTORSTORE_TYPE}")

    def process_new_pdfs(self) -> int:
        pdf_files = list(self.config.PDF_DIR.glob("*.pdf"))
        new_pdf_files = [p for p in pdf_files if p not in self.seen_files]
        total_pages = 0
        for pdf_path in new_pdf_files:
            loader = PyPDFLoader(str(pdf_path))
            docs: List[Document] = loader.load()
            self.vectorstore.add_documents(docs)
            self.seen_files.add(pdf_path)
            total_pages += len(docs)
            self.logger.info("Обработан файл %s, страниц: %d", pdf_path.name, len(docs))
        return total_pages

    def search_documents_and_display(self, query: str, k: int = 5) -> None:
        results = self.vectorstore.search_documents(query, k)
        if not results:
            self.logger.info("Нет результата для запроса: %s", query)
            return
        for i, r in enumerate(results, start=1):
            content = r.get("content", "Нет контента")
            self.logger.info("Документ №%d\nСодержимое: %s...", i, content[:400])

    def get_all_content(self, query: str, k: int = 5) -> None:
        results = self.vectorstore.get_all_contents(query, k)
        if not results:
            self.logger.info("Нет результата для запроса: %s", query)
            return
        for i, r in enumerate(results, start=1):
            file_name = r.get("file_name", "Неизвестно")
            page_number = r.get("page_number", "Неизвестно")
            score = r.get("score", None)
            content = r.get("content", "Нет контента")
            score_str = f"{score:.3f}" if isinstance(score, (int, float)) else "n/a"
            self.logger.info("Документ №%d | %s (стр. %s) | score=%s", i, file_name, page_number, score_str)
            self.logger.info("Содержимое:\n%s\n", content[:800])


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    cfg = Config()
    proc = PDFProcessor(cfg)
    imported = proc.process_new_pdfs()
    print(f"Импортировано страниц: {imported}")
    proc.get_all_content("chroma это", k=2)
    proc.search_documents_and_display("chroma это", k=5)

    def search(self, query: str, k: int = 4) -> List[str]:
        docs = self._db.similarity_search(query, k=k)
        return [d.page_content for d in docs]

if __name__ == "__main__":
    main()
