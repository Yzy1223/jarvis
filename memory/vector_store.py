"""
向量数据库接口 - 基于 Chroma 的本地向量存储
负责文本的 Embedding 和相似度检索
"""
from typing import Any, Dict, List, Optional, Tuple
from loguru import logger
import chromadb
from chromadb.config import Settings as ChromaSettings
from langchain_openai import OpenAIEmbeddings

from config.settings import settings


class VectorStore:
    """
    向量存储封装。
    使用 Chroma 作为本地向量数据库，OpenAI Embedding 模型生成向量。
    支持多个 collection（经验库、技能库、反思日志库）。
    """

    def __init__(self, collection_name: str):
        self.collection_name = collection_name

        # 初始化 Chroma 客户端（持久化到本地）
        self._client = chromadb.PersistentClient(
            path=settings.chroma_persist_dir,
            settings=ChromaSettings(anonymized_telemetry=False),
        )

        # 获取或创建 collection
        self._collection = self._client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},  # 余弦相似度
        )

        # Embedding 模型
        self._embeddings = OpenAIEmbeddings(
            model="text-embedding-3-large",
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
        )

        logger.info(f"VectorStore [{collection_name}] 初始化完成，"
                    f"当前文档数: {self._collection.count()}")

    def add(
        self,
        doc_id: str,
        text: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """添加或更新一条文档"""
        embedding = self._embeddings.embed_query(text)
        self._collection.upsert(
            ids=[doc_id],
            embeddings=[embedding],
            documents=[text],
            metadatas=[metadata or {}],
        )
        logger.debug(f"VectorStore [{self.collection_name}] 已存入: {doc_id}")

    def search(
        self,
        query: str,
        top_k: int = 5,
        where: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """
        相似度检索，返回 top_k 条结果。
        每条结果包含 id、document、metadata、distance。
        """
        query_embedding = self._embeddings.embed_query(query)
        results = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, max(self._collection.count(), 1)),
            where=where,
            include=["documents", "metadatas", "distances"],
        )

        hits = []
        if results and results["ids"]:
            for i, doc_id in enumerate(results["ids"][0]):
                hits.append({
                    "id": doc_id,
                    "document": results["documents"][0][i],
                    "metadata": results["metadatas"][0][i],
                    "distance": results["distances"][0][i],
                })

        logger.debug(f"VectorStore [{self.collection_name}] 检索到 {len(hits)} 条结果")
        return hits

    def get(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """按 ID 精确获取"""
        result = self._collection.get(ids=[doc_id], include=["documents", "metadatas"])
        if result and result["ids"]:
            return {
                "id": result["ids"][0],
                "document": result["documents"][0],
                "metadata": result["metadatas"][0],
            }
        return None

    def delete(self, doc_id: str) -> None:
        """删除一条文档"""
        self._collection.delete(ids=[doc_id])
        logger.debug(f"VectorStore [{self.collection_name}] 已删除: {doc_id}")

    def count(self) -> int:
        return self._collection.count()

    def update_metadata(self, doc_id: str, metadata: Dict[str, Any]) -> None:
        """更新文档的 metadata（如 use_count）"""
        existing = self.get(doc_id)
        if existing:
            merged = {**existing["metadata"], **metadata}
            self._collection.update(ids=[doc_id], metadatas=[merged])
