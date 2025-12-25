"""
Document Management API Endpoints
"""
from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from typing import List, Optional
import os
import uuid
from loguru import logger

from app.config import settings
from app.services.ingestion import document_ingester
from app.services.chunking import semantic_chunker
from app.services.all_algorithms import (
    metadata_embedding,
    vector_indexing,
    self_healing
)

router = APIRouter()

# In-memory storage for demo (replace with database in production)
documents_store = {}
embeddings_store = {}


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = None
):
    """
    Upload and process a document
    Supports PDF, DOCX, TXT, ZIP formats
    """
    try:
        # Validate file
        if not file.filename:
            raise HTTPException(status_code=400, detail="No file provided")
        
        file_ext = file.filename.split('.')[-1].lower()
        if file_ext not in settings.ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type. Allowed: {', '.join(settings.ALLOWED_EXTENSIONS)}"
            )
        
        # Generate unique document ID
        doc_id = str(uuid.uuid4())
        
        # Save file
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        file_path = os.path.join(settings.UPLOAD_DIR, f"{doc_id}_{file.filename}")
        
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        logger.info(f"File uploaded: {file_path}")
        
        # Process document with self-healing
        async def process_document():
            try:
                # Algorithm 1: Ingest document
                ingested_data = await self_healing.execute_with_healing(
                    document_ingester.ingest,
                    file_path
                )
                
                # Algorithm 2: Chunk document
                chunks = await self_healing.execute_with_healing(
                    semantic_chunker.chunk_document,
                    ingested_data
                )
                
                # Algorithm 3: Create embeddings
                chunks_with_embeddings = await self_healing.execute_with_healing(
                    metadata_embedding.embed_chunks,
                    chunks
                )
                
                # Store document and embeddings
                documents_store[doc_id] = {
                    "id": doc_id,
                    "filename": file.filename,
                    "file_path": file_path,
                    "ingested_data": ingested_data,
                    "chunks": chunks_with_embeddings,
                    "status": "processed"
                }
                
                embeddings_store[doc_id] = chunks_with_embeddings
                
                logger.info(f"Document processed: {doc_id}")
                
            except Exception as e:
                logger.error(f"Document processing failed: {str(e)}")
                documents_store[doc_id] = {
                    "id": doc_id,
                    "filename": file.filename,
                    "file_path": file_path,
                    "status": "failed",
                    "error": str(e)
                }
        
        # Process in background
        if background_tasks:
            background_tasks.add_task(process_document)
        else:
            await process_document()
        
        return {
            "document_id": doc_id,
            "filename": file.filename,
            "status": "processing",
            "message": "Document uploaded successfully. Processing in background."
        }
        
    except Exception as e:
        logger.error(f"Upload failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{document_id}")
async def get_document(document_id: str):
    """Get document information"""
    if document_id not in documents_store:
        raise HTTPException(status_code=404, detail="Document not found")
    
    doc = documents_store[document_id]
    
    # Return summary without full chunks
    return {
        "id": doc["id"],
        "filename": doc["filename"],
        "status": doc.get("status"),
        "chunk_count": len(doc.get("chunks", [])),
        "metadata": doc.get("ingested_data", {}).get("metadata", {})
    }


@router.get("/{document_id}/summary")
async def get_document_summary(document_id: str):
    """Get document summary"""
    if document_id not in documents_store:
        raise HTTPException(status_code=404, detail="Document not found")
    
    doc = documents_store[document_id]
    ingested_data = doc.get("ingested_data", {})
    
    # Create summary
    metadata = ingested_data.get("metadata", {})
    content = ingested_data.get("content", [])
    
    summary = {
        "document_id": document_id,
        "filename": doc["filename"],
        "file_type": ingested_data.get("file_type"),
        "metadata": metadata,
        "preview": content[:3] if content else []  # First 3 paragraphs/pages
    }
    
    return summary


@router.delete("/{document_id}")
async def delete_document(document_id: str):
    """Delete a document"""
    if document_id not in documents_store:
        raise HTTPException(status_code=404, detail="Document not found")
    
    doc = documents_store[document_id]
    
    # Delete file
    try:
        if os.path.exists(doc["file_path"]):
            os.remove(doc["file_path"])
    except Exception as e:
        logger.warning(f"Failed to delete file: {str(e)}")
    
    # Remove from stores
    del documents_store[document_id]
    if document_id in embeddings_store:
        del embeddings_store[document_id]
    
    return {"message": "Document deleted successfully"}


@router.get("/")
async def list_documents():
    """List all documents"""
    docs_list = []
    for doc_id, doc in documents_store.items():
        docs_list.append({
            "id": doc_id,
            "filename": doc["filename"],
            "status": doc.get("status"),
            "chunk_count": len(doc.get("chunks", []))
        })
    
    return {"documents": docs_list, "total": len(docs_list)}
