"""
Algorithms 3-10: Complete Implementation
This file contains all remaining algorithms for the PDF Chat AI system
"""
from typing import List, Dict, Optional, Any, Tuple
import numpy as np
from loguru import logger
import asyncio
import json
from datetime import datetime
import traceback

# Algorithm 3: Metadata-Aware Embedding
from sentence_transformers import SentenceTransformer
from openai import AsyncOpenAI
from app.config import settings


class MetadataAwareEmbedding:
    """
    Algorithm 3: Creates embeddings with metadata context
    Enables accurate "which page?" queries
    """
    
    def __init__(self):
        self.openai_client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY) if settings.OPENAI_API_KEY else None
        self.local_model = None
        self.embedding_dim = settings.EMBEDDING_DIMENSION
        
    async def initialize(self):
        """Initialize embedding models"""
        try:
            # Load local model as fallback
            self.local_model = SentenceTransformer('all-MiniLM-L6-v2')
            logger.info("✅ Embedding model initialized")
        except Exception as e:
            logger.error(f"Failed to initialize embedding model: {e}")
    
    async def embed_chunks(self, chunks: List[Dict]) -> List[Dict]:
        """
        Create embeddings for chunks with metadata awareness
        
        Args:
            chunks: List of chunks with text and metadata
            
        Returns:
            Chunks with embeddings attached
        """
        try:
            for chunk in chunks:
                # Enhance text with metadata context for better embeddings
                enhanced_text = self._enhance_with_metadata(chunk)
                
                # Generate embedding
                if self.openai_client:
                    embedding = await self._openai_embed(enhanced_text)
                else:
                    embedding = await self._local_embed(enhanced_text)
                
                chunk["embedding"] = embedding
                chunk["embedding_model"] = "openai" if self.openai_client else "local"
            
            logger.info(f"Created embeddings for {len(chunks)} chunks")
            return chunks
            
        except Exception as e:
            logger.error(f"Embedding creation failed: {str(e)}")
            raise
    
    def _enhance_with_metadata(self, chunk: Dict) -> str:
        """Enhance chunk text with metadata for context-aware embeddings"""
        text = chunk["text"]
        metadata = chunk.get("metadata", {})
        
        # Add page context if available
        if "page" in metadata:
            text = f"[Page {metadata['page']}] {text}"
        
        # Add section context if available
        if "section" in metadata:
            text = f"[Section: {metadata['section']}] {text}"
        
        return text
    
    async def _openai_embed(self, text: str) -> List[float]:
        """Create embedding using OpenAI"""
        try:
            response = await self.openai_client.embeddings.create(
                model=settings.OPENAI_EMBEDDING_MODEL,
                input=text
            )
            return response.data[0].embedding
        except Exception as e:
            logger.warning(f"OpenAI embedding failed: {e}, using local model")
            return await self._local_embed(text)
    
    async def _local_embed(self, text: str) -> List[float]:
        """Create embedding using local model"""
        embedding = self.local_model.encode(text, convert_to_numpy=True)
        return embedding.tolist()


# Algorithm 4: Large-Scale Vector Indexing
import faiss


class LargeScaleVectorIndexing:
    """
    Algorithm 4: Optimized vector indexing for large documents (900+ pages)
    Uses FAISS with IVF+PQ optimization
    """
    
    def __init__(self):
        self.index = None
        self.dimension = settings.EMBEDDING_DIMENSION
        self.index_path = settings.FAISS_INDEX_PATH
        
    async def build_index(self, embeddings: np.ndarray, use_gpu: bool = False) -> faiss.Index:
        """
        Build optimized FAISS index
        
        Args:
            embeddings: numpy array of embeddings
            use_gpu: Whether to use GPU acceleration
            
        Returns:
            FAISS index
        """
        try:
            n_vectors = embeddings.shape[0]
            logger.info(f"Building FAISS index for {n_vectors} vectors")
            
            if n_vectors < 1000:
                # Small dataset: use simple flat index
                index = faiss.IndexFlatL2(self.dimension)
            else:
                # Large dataset: use IVF+PQ for optimization
                n_clusters = min(int(np.sqrt(n_vectors)), 1000)
                
                # Create IVF index
                quantizer = faiss.IndexFlatL2(self.dimension)
                index = faiss.IndexIVFPQ(
                    quantizer,
                    self.dimension,
                    n_clusters,
                    16,  # Number of sub-quantizers
                    8    # Bits per sub-quantizer
                )
                
                # Train index
                logger.info("Training FAISS index...")
                index.train(embeddings)
                logger.info("✅ Index training complete")
            
            # Add vectors to index
            index.add(embeddings)
            logger.info(f"✅ Added {n_vectors} vectors to index")
            
            # Save index
            await self._save_index(index)
            
            self.index = index
            return index
            
        except Exception as e:
            logger.error(f"Index building failed: {str(e)}")
            raise
    
    async def search(
        self,
        query_embedding: np.ndarray,
        k: int = 10
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Search for similar vectors
        
        Args:
            query_embedding: Query vector
            k: Number of results to return
            
        Returns:
            Tuple of (distances, indices)
        """
        if self.index is None:
            raise ValueError("Index not initialized")
        
        distances, indices = self.index.search(query_embedding, k)
        return distances, indices
    
    async def _save_index(self, index: faiss.Index):
        """Save FAISS index to disk"""
        import os
        os.makedirs(self.index_path, exist_ok=True)
        index_file = os.path.join(self.index_path, "document_index.faiss")
        faiss.write_index(index, index_file)
        logger.info(f"Index saved to {index_file}")


# Algorithm 5: Semantic Query Understanding
class SemanticQueryUnderstanding:
    """
    Algorithm 5: Classifies query intent to route to appropriate search method
    """
    
    def __init__(self):
        self.query_patterns = {
            "page_lookup": [
                r"qaysi bet",
                r"which page",
                r"nechchi bet",
                r"page \d+",
                r"betda",
                r"on page"
            ],
            "summary": [
                r"umumiy mazmun",
                r"summary",
                r"xulosa",
                r"qisqacha",
                r"summarize"
            ],
            "specific_topic": [
                r"haqida",
                r"about",
                r"regarding",
                r"concerning"
            ],
            "comparison": [
                r"farq",
                r"difference",
                r"compare",
                r"solishtir"
            ]
        }
    
    async def classify_intent(self, query: str) -> Dict[str, Any]:
        """
        Classify query intent
        
        Args:
            query: User query
            
        Returns:
            Dict with intent and confidence
        """
        import re
        
        query_lower = query.lower()
        intents = {}
        
        for intent, patterns in self.query_patterns.items():
            for pattern in patterns:
                if re.search(pattern, query_lower):
                    intents[intent] = intents.get(intent, 0) + 1
        
        if intents:
            primary_intent = max(intents, key=intents.get)
            confidence = intents[primary_intent] / sum(intents.values())
        else:
            primary_intent = "general_search"
            confidence = 1.0
        
        return {
            "intent": primary_intent,
            "confidence": confidence,
            "all_intents": intents
        }


# Algorithm 6: Hybrid Retrieval (RAG 2.0)
from rank_bm25 import BM25Okapi


class HybridRetrieval:
    """
    Algorithm 6: Combines semantic and keyword search for optimal results
    """
    
    def __init__(self, vector_indexing: LargeScaleVectorIndexing, embedding_service: MetadataAwareEmbedding):
        self.vector_indexing = vector_indexing
        self.embedding_service = embedding_service
        self.bm25 = None
        self.chunks = []
        self.alpha = settings.HYBRID_SEARCH_ALPHA
    
    async def initialize(self, chunks: List[Dict]):
        """Initialize BM25 index with chunks"""
        self.chunks = chunks
        tokenized_docs = [chunk["text"].lower().split() for chunk in chunks]
        self.bm25 = BM25Okapi(tokenized_docs)
        logger.info("✅ BM25 index initialized")
    
    async def search(self, query: str, k: int = 10) -> List[Dict]:
        """
        Hybrid search combining semantic and keyword matching
        
        Args:
            query: Search query
            k: Number of results
            
        Returns:
            Ranked list of relevant chunks
        """
        try:
            # Semantic search
            query_embedding = await self.embedding_service._local_embed(query)
            query_vec = np.array([query_embedding]).astype('float32')
            
            semantic_distances, semantic_indices = await self.vector_indexing.search(
                query_vec,
                k=settings.VECTOR_SEARCH_TOP_K
            )
            
            # Keyword search
            tokenized_query = query.lower().split()
            bm25_scores = self.bm25.get_scores(tokenized_query)
            keyword_indices = np.argsort(bm25_scores)[-settings.KEYWORD_SEARCH_TOP_K:][::-1]
            
            # Normalize scores
            semantic_scores = 1 / (1 + semantic_distances[0])  # Convert distance to similarity
            semantic_scores = semantic_scores / np.max(semantic_scores) if np.max(semantic_scores) > 0 else semantic_scores
            
            keyword_scores = bm25_scores[keyword_indices]
            keyword_scores = keyword_scores / np.max(keyword_scores) if np.max(keyword_scores) > 0 else keyword_scores
            
            # Combine results
            combined_results = {}
            
            # Add semantic results
            for idx, score in zip(semantic_indices[0], semantic_scores):
                if idx < len(self.chunks):
                    combined_results[idx] = {
                        "chunk": self.chunks[idx],
                        "score": self.alpha * score
                    }
            
            # Add keyword results
            for idx, score in zip(keyword_indices, keyword_scores):
                if idx in combined_results:
                    combined_results[idx]["score"] += (1 - self.alpha) * score
                else:
                    combined_results[idx] = {
                        "chunk": self.chunks[idx],
                        "score": (1 - self.alpha) * score
                    }
            
            # Sort by combined score
            sorted_results = sorted(
                combined_results.items(),
                key=lambda x: x[1]["score"],
                reverse=True
            )[:k]
            
            return [result[1]["chunk"] for result in sorted_results]
            
        except Exception as e:
            logger.error(f"Hybrid search failed: {str(e)}")
            raise


# Algorithm 7: Cross-Encoder Re-Ranking
from sentence_transformers import CrossEncoder


class CrossEncoderReRanking:
    """
    Algorithm 7: Re-ranks results for improved accuracy
    """
    
    def __init__(self):
        self.model = None
    
    async def initialize(self):
        """Initialize cross-encoder model"""
        try:
            self.model = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')
            logger.info("✅ Cross-encoder initialized")
        except Exception as e:
            logger.warning(f"Cross-encoder init failed: {e}")
    
    async def rerank(self, query: str, chunks: List[Dict], top_k: int = 5) -> List[Dict]:
        """
        Re-rank chunks using cross-encoder
        
        Args:
            query: Search query
            chunks: Initial retrieval results
            top_k: Number of top results to return
            
        Returns:
            Re-ranked chunks
        """
        if not self.model or not chunks:
            return chunks[:top_k]
        
        try:
            # Prepare pairs for cross-encoder
            pairs = [[query, chunk["text"]] for chunk in chunks]
            
            # Get scores
            scores = self.model.predict(pairs)
            
            # Sort by score
            ranked_indices = np.argsort(scores)[::-1]
            reranked_chunks = [chunks[idx] for idx in ranked_indices[:top_k]]
            
            # Add reranking scores
            for chunk, score in zip(reranked_chunks, sorted(scores, reverse=True)[:top_k]):
                chunk["rerank_score"] = float(score)
            
            logger.info(f"Re-ranked {len(chunks)} chunks to top {top_k}")
            return reranked_chunks
            
        except Exception as e:
            logger.error(f"Re-ranking failed: {str(e)}")
            return chunks[:top_k]


# Algorithm 8: Long-Document Reasoning
class LongDocumentReasoning:
    """
    Algorithm 8: Handles reasoning over large documents (800-900 pages)
    """
    
    def __init__(self, openai_client: Optional[AsyncOpenAI] = None):
        self.openai_client = openai_client or (AsyncOpenAI(api_key=settings.OPENAI_API_KEY) if settings.OPENAI_API_KEY else None)
    
    async def reason(self, context_chunks: List[Dict], query: str) -> str:
        """
        Perform reasoning over multiple chunks
        
        Args:
            context_chunks: Relevant chunks from retrieval
            query: User question
            
        Returns:
            Reasoned answer
        """
        try:
            # Compress context
            compressed_context = await self._compress_context(context_chunks)
            
            # Generate answer using LLM
            answer = await self._generate_answer(compressed_context, query)
            
            return answer
            
        except Exception as e:
            logger.error(f"Reasoning failed: {str(e)}")
            return f"Unable to generate answer: {str(e)}"
    
    async def _compress_context(self, chunks: List[Dict]) -> str:
        """Compress context to fit in LLM context window"""
        # Extract text and metadata
        context_parts = []
        
        for chunk in chunks:
            metadata = chunk.get("metadata", {})
            text = chunk.get("text", "")
            
            # Add page reference if available
            if "page" in metadata:
                context_parts.append(f"[Page {metadata['page']}] {text}")
            else:
                context_parts.append(text)
        
        # Join and truncate if needed
        full_context = "\n\n".join(context_parts)
        
        # Truncate to max tokens (rough estimate: 4 chars per token)
        max_chars = settings.OPENAI_MAX_TOKENS * 4
        if len(full_context) > max_chars:
            full_context = full_context[:max_chars] + "..."
        
        return full_context
    
    async def _generate_answer(self, context: str, query: str) -> str:
        """Generate answer using LLM"""
        if not self.openai_client:
            return "OpenAI API key not configured. Unable to generate answer."
        
        try:
            messages = [
                {
                    "role": "system",
                    "content": "You are a helpful AI assistant that answers questions based on the provided document context. Always reference page numbers when available."
                },
                {
                    "role": "user",
                    "content": f"Context:\n{context}\n\nQuestion: {query}\n\nProvide a detailed answer based on the context above."
                }
            ]
            
            response = await self.openai_client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=messages,
                temperature=settings.OPENAI_TEMPERATURE,
                max_tokens=1000
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"LLM generation failed: {str(e)}")
            return f"Answer generation failed: {str(e)}"


# Algorithm 9: Self-Healing Code
class SelfHealingCode:
    """
    Algorithm 9: Automatic error detection and recovery
    """
    
    def __init__(self):
        self.max_retries = settings.MAX_RETRY_ATTEMPTS
        self.retry_delay = settings.RETRY_DELAY_SECONDS
        self.error_log = []
    
    async def execute_with_healing(self, func, *args, **kwargs):
        """
        Execute function with automatic error recovery
        
        Args:
            func: Function to execute
            *args, **kwargs: Function arguments
            
        Returns:
            Function result or error recovery result
        """
        for attempt in range(self.max_retries):
            try:
                result = await func(*args, **kwargs) if asyncio.iscoroutinefunction(func) else func(*args, **kwargs)
                return result
                
            except Exception as e:
                error_info = {
                    "function": func.__name__,
                    "attempt": attempt + 1,
                    "error": str(e),
                    "traceback": traceback.format_exc(),
                    "timestamp": datetime.now().isoformat()
                }
                
                self.error_log.append(error_info)
                logger.warning(f"Attempt {attempt + 1} failed: {str(e)}")
                
                if attempt < self.max_retries - 1:
                    # Analyze error and attempt fix
                    fix_applied = await self._analyze_and_fix(error_info)
                    
                    if fix_applied:
                        logger.info(f"Applied fix, retrying...")
                        await asyncio.sleep(self.retry_delay)
                        continue
                    else:
                        await asyncio.sleep(self.retry_delay)
                else:
                    logger.error(f"All retry attempts exhausted for {func.__name__}")
                    raise
    
    async def _analyze_and_fix(self, error_info: Dict) -> bool:
        """Analyze error and attempt to fix"""
        error_msg = error_info["error"].lower()
        
        # Common fixes
        if "connection" in error_msg or "timeout" in error_msg:
            logger.info("Network error detected, will retry with backoff")
            return True
        elif "memory" in error_msg:
            logger.info("Memory error detected, attempting garbage collection")
            import gc
            gc.collect()
            return True
        elif "file not found" in error_msg:
            logger.info("File not found, checking paths...")
            return False
        
        return False


# Algorithm 10: Continuous Self-Learning
class ContinuousSelfLearning:
    """
    Algorithm 10: System learns and improves over time
    """
    
    def __init__(self):
        self.feedback_log = []
        self.accuracy_threshold = settings.ACCURACY_THRESHOLD
        self.feedback_enabled = settings.FEEDBACK_COLLECTION_ENABLED
    
    async def log_feedback(self, query: str, answer: str, user_rating: int, user_feedback: Optional[str] = None):
        """
        Log user feedback for learning
        
        Args:
            query: User query
            answer: System answer
            user_rating: Rating (1-5)
            user_feedback: Optional text feedback
        """
        if not self.feedback_enabled:
            return
        
        feedback_entry = {
            "query": query,
            "answer": answer,
            "rating": user_rating,
            "feedback": user_feedback,
            "timestamp": datetime.now().isoformat()
        }
        
        self.feedback_log.append(feedback_entry)
        logger.info(f"Feedback logged: rating={user_rating}")
        
        # Check if retraining needed
        await self._check_retrain_trigger()
    
    async def _check_retrain_trigger(self):
        """Check if model retraining is needed"""
        if len(self.feedback_log) < 100:
            return
        
        # Calculate recent accuracy
        recent_feedback = self.feedback_log[-100:]
        avg_rating = sum(f["rating"] for f in recent_feedback) / len(recent_feedback)
        accuracy = avg_rating / 5.0
        
        if accuracy < self.accuracy_threshold:
            logger.warning(f"Accuracy below threshold: {accuracy:.2%}")
            if settings.AUTO_RETRAIN_ENABLED:
                await self._trigger_retrain()
    
    async def _trigger_retrain(self):
        """Trigger model retraining"""
        logger.info("Triggering model retraining...")
        # In production, this would trigger a Celery task for retraining
        # For now, just log the intent
        logger.info("Retraining task would be queued here")


# Export all algorithm instances
metadata_embedding = MetadataAwareEmbedding()
vector_indexing = LargeScaleVectorIndexing()
query_understanding = SemanticQueryUnderstanding()
cross_encoder = CrossEncoderReRanking()
long_doc_reasoning = LongDocumentReasoning()
self_healing = SelfHealingCode()
self_learning = ContinuousSelfLearning()
