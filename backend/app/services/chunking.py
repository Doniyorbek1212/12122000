"""
Algorithm 2: Hierarchical Semantic Chunking
Implements smart content segmentation: Page → Section → Paragraph
"""
from typing import List, Dict, Optional
from loguru import logger
import re
import nltk
from nltk.tokenize import sent_tokenize, word_tokenize
from app.config import settings


class HierarchicalSemanticChunker:
    """
    Hierarchical semantic chunking system that preserves document structure
    while creating optimal chunks for embedding and retrieval
    """
    
    def __init__(self):
        self.chunk_size = settings.CHUNK_SIZE
        self.chunk_overlap = settings.CHUNK_OVERLAP
        self.max_chunk_size = self.chunk_size * 2  # Allow some flexibility
        
        # Ensure NLTK data is available
        try:
            nltk.data.find('tokenizers/punkt')
        except LookupError:
            nltk.download('punkt')
    
    async def chunk_document(self, document: Dict) -> List[Dict]:
        """
        Main chunking method that processes entire document hierarchically
        
        Args:
            document: Document data from ingestion
            
        Returns:
            List of semantic chunks with metadata
        """
        try:
            file_type = document.get("file_type")
            content = document.get("content", [])
            metadata = document.get("metadata", {})
            
            if file_type == "pdf":
                return await self._chunk_pdf(content, metadata)
            elif file_type == "docx":
                return await self._chunk_docx(content, metadata)
            elif file_type == "txt":
                return await self._chunk_txt(content, metadata)
            else:
                # Generic chunking
                return await self._chunk_generic(content, metadata)
                
        except Exception as e:
            logger.error(f"Chunking failed: {str(e)}")
            raise
    
    async def _chunk_pdf(self, content: List[Dict], metadata: Dict) -> List[Dict]:
        """Chunk PDF content maintaining page hierarchy"""
        chunks = []
        chunk_id = 0
        
        for page_data in content:
            page_num = page_data.get("page", 0)
            text = page_data.get("text", "")
            
            if not text:
                continue
            
            # Split page into sections (detect headings, breaks, etc.)
            sections = self._detect_sections(text)
            
            for section_idx, section in enumerate(sections):
                # Split section into paragraphs
                paragraphs = self._split_paragraphs(section)
                
                for para_idx, paragraph in enumerate(paragraphs):
                    # Create chunks from paragraph
                    para_chunks = self._create_chunks_from_text(
                        text=paragraph,
                        max_size=self.chunk_size,
                        overlap=self.chunk_overlap
                    )
                    
                    for chunk_idx, chunk_text in enumerate(para_chunks):
                        token_count = self._count_tokens(chunk_text)
                        
                        if token_count > 0:
                            chunks.append({
                                "chunk_id": chunk_id,
                                "text": chunk_text,
                                "metadata": {
                                    "page": page_num,
                                    "section": section_idx,
                                    "paragraph": para_idx,
                                    "chunk_index": chunk_idx,
                                    "token_count": token_count,
                                    "char_count": len(chunk_text),
                                    "hierarchy": f"page_{page_num}/section_{section_idx}/para_{para_idx}/chunk_{chunk_idx}"
                                }
                            })
                            chunk_id += 1
        
        logger.info(f"Created {len(chunks)} chunks from {metadata.get('total_pages', 0)} pages")
        return chunks
    
    async def _chunk_docx(self, content: List[Dict], metadata: Dict) -> List[Dict]:
        """Chunk DOCX content maintaining section hierarchy"""
        chunks = []
        chunk_id = 0
        
        current_section = "document"
        
        for para_data in content:
            para_num = para_data.get("paragraph", 0)
            text = para_data.get("text", "")
            section = para_data.get("section", "document")
            
            if not text:
                continue
            
            current_section = section
            
            # Create chunks from paragraph
            para_chunks = self._create_chunks_from_text(
                text=text,
                max_size=self.chunk_size,
                overlap=self.chunk_overlap
            )
            
            for chunk_idx, chunk_text in enumerate(para_chunks):
                token_count = self._count_tokens(chunk_text)
                
                if token_count > 0:
                    chunks.append({
                        "chunk_id": chunk_id,
                        "text": chunk_text,
                        "metadata": {
                            "section": current_section,
                            "paragraph": para_num,
                            "chunk_index": chunk_idx,
                            "token_count": token_count,
                            "char_count": len(chunk_text),
                            "hierarchy": f"section_{section}/para_{para_num}/chunk_{chunk_idx}"
                        }
                    })
                    chunk_id += 1
        
        logger.info(f"Created {len(chunks)} chunks from {metadata.get('total_paragraphs', 0)} paragraphs")
        return chunks
    
    async def _chunk_txt(self, content: List[Dict], metadata: Dict) -> List[Dict]:
        """Chunk plain text content"""
        chunks = []
        chunk_id = 0
        
        for para_data in content:
            para_num = para_data.get("paragraph", 0)
            text = para_data.get("text", "")
            
            if not text:
                continue
            
            # Create chunks from paragraph
            para_chunks = self._create_chunks_from_text(
                text=text,
                max_size=self.chunk_size,
                overlap=self.chunk_overlap
            )
            
            for chunk_idx, chunk_text in enumerate(para_chunks):
                token_count = self._count_tokens(chunk_text)
                
                if token_count > 0:
                    chunks.append({
                        "chunk_id": chunk_id,
                        "text": chunk_text,
                        "metadata": {
                            "paragraph": para_num,
                            "chunk_index": chunk_idx,
                            "token_count": token_count,
                            "char_count": len(chunk_text),
                            "hierarchy": f"para_{para_num}/chunk_{chunk_idx}"
                        }
                    })
                    chunk_id += 1
        
        logger.info(f"Created {len(chunks)} chunks from text file")
        return chunks
    
    async def _chunk_generic(self, content: any, metadata: Dict) -> List[Dict]:
        """Generic chunking for unknown formats"""
        if isinstance(content, str):
            text = content
        elif isinstance(content, list):
            text = " ".join([str(item.get("text", "")) for item in content])
        else:
            text = str(content)
        
        chunks = []
        chunk_id = 0
        
        para_chunks = self._create_chunks_from_text(
            text=text,
            max_size=self.chunk_size,
            overlap=self.chunk_overlap
        )
        
        for chunk_idx, chunk_text in enumerate(para_chunks):
            token_count = self._count_tokens(chunk_text)
            
            if token_count > 0:
                chunks.append({
                    "chunk_id": chunk_id,
                    "text": chunk_text,
                    "metadata": {
                        "chunk_index": chunk_idx,
                        "token_count": token_count,
                        "char_count": len(chunk_text),
                        "hierarchy": f"chunk_{chunk_idx}"
                    }
                })
                chunk_id += 1
        
        return chunks
    
    def _detect_sections(self, text: str) -> List[str]:
        """Detect sections in text based on headers, line breaks, etc."""
        # Split by double line breaks (common section separator)
        sections = re.split(r'\n\n+', text)
        
        # Filter empty sections
        sections = [s.strip() for s in sections if s.strip()]
        
        return sections if sections else [text]
    
    def _split_paragraphs(self, text: str) -> List[str]:
        """Split text into paragraphs"""
        # Split by line breaks or sentence boundaries
        paragraphs = re.split(r'\n+', text)
        paragraphs = [p.strip() for p in paragraphs if p.strip()]
        
        return paragraphs if paragraphs else [text]
    
    def _create_chunks_from_text(
        self,
        text: str,
        max_size: int,
        overlap: int
    ) -> List[str]:
        """
        Create overlapping chunks from text while respecting sentence boundaries
        """
        if not text:
            return []
        
        # Tokenize into sentences
        sentences = sent_tokenize(text)
        
        chunks = []
        current_chunk = []
        current_length = 0
        
        for sentence in sentences:
            sentence_length = self._count_tokens(sentence)
            
            # If single sentence exceeds max_size, split it
            if sentence_length > max_size:
                # Save current chunk if exists
                if current_chunk:
                    chunks.append(" ".join(current_chunk))
                    current_chunk = []
                    current_length = 0
                
                # Split long sentence into smaller pieces
                words = sentence.split()
                temp_chunk = []
                temp_length = 0
                
                for word in words:
                    word_length = len(word.split()) 
                    if temp_length + word_length > max_size:
                        chunks.append(" ".join(temp_chunk))
                        # Keep overlap
                        overlap_words = temp_chunk[-overlap:] if len(temp_chunk) > overlap else temp_chunk
                        temp_chunk = overlap_words + [word]
                        temp_length = len(temp_chunk)
                    else:
                        temp_chunk.append(word)
                        temp_length += word_length
                
                if temp_chunk:
                    chunks.append(" ".join(temp_chunk))
                
                continue
            
            # Check if adding sentence exceeds max_size
            if current_length + sentence_length > max_size:
                # Save current chunk
                if current_chunk:
                    chunks.append(" ".join(current_chunk))
                
                # Start new chunk with overlap
                if overlap > 0 and len(current_chunk) > 0:
                    # Keep last few sentences as overlap
                    overlap_sentences = current_chunk[-2:] if len(current_chunk) > 2 else current_chunk
                    current_chunk = overlap_sentences + [sentence]
                    current_length = sum(self._count_tokens(s) for s in current_chunk)
                else:
                    current_chunk = [sentence]
                    current_length = sentence_length
            else:
                current_chunk.append(sentence)
                current_length += sentence_length
        
        # Add remaining chunk
        if current_chunk:
            chunks.append(" ".join(current_chunk))
        
        return chunks
    
    def _count_tokens(self, text: str) -> int:
        """
        Approximate token count (rough estimation)
        More accurate token counting should use the actual tokenizer
        """
        # Simple word-based token count (roughly 1 token per word)
        # Add 20% for subword tokens
        words = len(text.split())
        return int(words * 1.2)


# Singleton instance
semantic_chunker = HierarchicalSemanticChunker()
