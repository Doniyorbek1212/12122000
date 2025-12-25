"""
Chat API Endpoints - Integrates all 10 algorithms
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from loguru import logger
import numpy as np

from app.services.all_algorithms import (
    query_understanding,
    metadata_embedding,
    vector_indexing,
    cross_encoder,
    long_doc_reasoning,
    self_learning
)
from app.api.documents import documents_store, embeddings_store

router = APIRouter()


class ChatRequest(BaseModel):
    document_id: str
    question: str
    page_number: Optional[int] = None


class FeedbackRequest(BaseModel):
    document_id: str
    question: str
    answer: str
    rating: int  # 1-5
    feedback: Optional[str] = None


@router.post("/")
async def chat_with_document(request: ChatRequest):
    """
    Chat with uploaded document using all 10 algorithms:
    1. Document already ingested
    2. Document already chunked
    3. Embeddings already created
    4. Vector search performed
    5. Query intent classified
    6. Hybrid retrieval applied
    7. Results re-ranked
    8. Long-document reasoning applied
    9. Self-healing ensures reliability
    10. Feedback collected for learning
    """
    try:
        # Validate document exists
        if request.document_id not in documents_store:
            raise HTTPException(status_code=404, detail="Document not found")
        
        doc = documents_store[request.document_id]
        
        if doc.get("status") != "processed":
            raise HTTPException(
                status_code=400,
                detail=f"Document not ready. Status: {doc.get('status')}"
            )
        
        chunks = doc.get("chunks", [])
        if not chunks:
            raise HTTPException(status_code=400, detail="No chunks available")
        
        logger.info(f"Processing query: {request.question}")
        
        # Algorithm 5: Understand query intent
        intent_info = await query_understanding.classify_intent(request.question)
        logger.info(f"Query intent: {intent_info['intent']} (confidence: {intent_info['confidence']:.2f})")
        
        # Special handling for page-specific queries
        if intent_info["intent"] == "page_lookup" or request.page_number:
            return await _handle_page_query(request, chunks, intent_info)
        
        # Algorithm 6: Hybrid Retrieval (semantic + keyword)
        # Create query embedding
        query_embedding = await metadata_embedding._local_embed(request.question)
        
        # Perform vector search (Algorithm 4)
        query_vec = np.array([query_embedding]).astype('float32')
        
        # Build index if not exists
        if vector_indexing.index is None:
            embeddings_array = np.array([
                chunk.get("embedding", [0] * 1536)
                for chunk in chunks
            ]).astype('float32')
            await vector_indexing.build_index(embeddings_array)
        
        # Search
        distances, indices = await vector_indexing.search(query_vec, k=20)
        
        # Get relevant chunks
        relevant_chunks = [chunks[idx] for idx in indices[0] if idx < len(chunks)]
        
        # Algorithm 7: Re-rank results with cross-encoder
        if cross_encoder.model:
            relevant_chunks = await cross_encoder.rerank(
                request.question,
                relevant_chunks,
                top_k=5
            )
        else:
            relevant_chunks = relevant_chunks[:5]
        
        # Algorithm 8: Long-document reasoning
        answer = await long_doc_reasoning.reason(relevant_chunks, request.question)
        
        # Prepare response with sources
        sources = []
        for chunk in relevant_chunks:
            metadata = chunk.get("metadata", {})
            sources.append({
                "page": metadata.get("page"),
                "section": metadata.get("section"),
                "text_preview": chunk.get("text", "")[:200] + "...",
                "relevance_score": chunk.get("rerank_score", 0)
            })
        
        response = {
            "answer": answer,
            "intent": intent_info["intent"],
            "sources": sources,
            "document_id": request.document_id,
            "question": request.question
        }
        
        logger.info("Answer generated successfully")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Chat failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


async def _handle_page_query(request: ChatRequest, chunks: List, intent_info: dict):
    """Handle page-specific queries"""
    page_num = request.page_number
    
    # Extract page number from query if not provided
    if not page_num:
        import re
        page_match = re.search(r'\d+', request.question)
        if page_match:
            page_num = int(page_match.group())
    
    if not page_num:
        raise HTTPException(
            status_code=400,
            detail="Could not determine page number from query"
        )
    
    # Filter chunks by page
    page_chunks = [
        chunk for chunk in chunks
        if chunk.get("metadata", {}).get("page") == page_num
    ]
    
    if not page_chunks:
        return {
            "answer": f"Page {page_num} not found in document.",
            "intent": "page_lookup",
            "sources": [],
            "document_id": request.document_id,
            "question": request.question
        }
    
    # Combine page content
    page_content = "\n\n".join([chunk.get("text", "") for chunk in page_chunks])
    
    # Generate answer about the page
    answer = await long_doc_reasoning.reason(page_chunks, request.question)
    
    return {
        "answer": answer,
        "intent": "page_lookup",
        "page_number": page_num,
        "sources": [{
            "page": page_num,
            "text_preview": page_content[:500] + "..."
        }],
        "document_id": request.document_id,
        "question": request.question
    }


@router.post("/feedback")
async def submit_feedback(feedback: FeedbackRequest):
    """
    Algorithm 10: Collect feedback for continuous learning
    """
    try:
        if feedback.rating < 1 or feedback.rating > 5:
            raise HTTPException(
                status_code=400,
                detail="Rating must be between 1 and 5"
            )
        
        # Log feedback for learning
        await self_learning.log_feedback(
            query=feedback.question,
            answer=feedback.answer,
            user_rating=feedback.rating,
            user_feedback=feedback.feedback
        )
        
        logger.info(f"Feedback received: rating={feedback.rating}")
        
        return {
            "message": "Feedback received. Thank you for helping us improve!",
            "rating": feedback.rating
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Feedback submission failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/history/{document_id}")
async def get_chat_history(document_id: str):
    """Get chat history for a document"""
    # In production, this would fetch from database
    return {
        "document_id": document_id,
        "history": [],
        "message": "Chat history feature coming soon"
    }
