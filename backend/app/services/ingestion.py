"""
Algorithm 1: Universal Document Ingestion
Supports PDF, DOCX, TXT, ZIP, and OCR for scanned documents
"""
import os
import io
import zipfile
import mimetypes
from typing import Dict, List, Optional, Tuple
from pathlib import Path
import aiofiles
from loguru import logger

# Document processing libraries
import PyPDF2
import pdfplumber
from pdf2image import convert_from_path
from docx import Document as DocxDocument
import pytesseract
from PIL import Image
try:
    from paddleocr import PaddleOCR
    PADDLE_AVAILABLE = True
except:
    PADDLE_AVAILABLE = False

from app.config import settings
from app.core.exceptions import DocumentProcessingException


class UniversalDocumentIngester:
    """
    Universal document ingestion system supporting multiple formats
    with OCR capabilities for scanned documents
    """
    
    def __init__(self):
        self.supported_formats = settings.ALLOWED_EXTENSIONS
        self.max_file_size = settings.MAX_FILE_SIZE
        
        # Initialize OCR engines
        if PADDLE_AVAILABLE and settings.PADDLE_OCR_ENABLED:
            try:
                self.paddle_ocr = PaddleOCR(
                    use_angle_cls=True,
                    lang=settings.PADDLE_OCR_LANG,
                    use_gpu=False
                )
                logger.info("✅ PaddleOCR initialized")
            except Exception as e:
                logger.warning(f"PaddleOCR initialization failed: {e}")
                self.paddle_ocr = None
        else:
            self.paddle_ocr = None
    
    async def ingest(self, file_path: str) -> Dict:
        """
        Main ingestion method - routes to appropriate processor
        
        Args:
            file_path: Path to the document file
            
        Returns:
            Dictionary with extracted text, metadata, and page information
        """
        try:
            # Validate file
            await self._validate_file(file_path)
            
            # Detect file type
            file_type = self._detect_file_type(file_path)
            logger.info(f"Processing {file_type} file: {file_path}")
            
            # Route to appropriate processor
            if file_type == "pdf":
                return await self._process_pdf(file_path)
            elif file_type in ["docx", "doc"]:
                return await self._process_docx(file_path)
            elif file_type == "txt":
                return await self._process_txt(file_path)
            elif file_type == "zip":
                return await self._process_zip(file_path)
            else:
                raise DocumentProcessingException(
                    f"Unsupported file type: {file_type}"
                )
                
        except Exception as e:
            logger.error(f"Document ingestion failed: {str(e)}")
            raise DocumentProcessingException(f"Failed to process document: {str(e)}")
    
    async def _validate_file(self, file_path: str):
        """Validate file exists and size is acceptable"""
        if not os.path.exists(file_path):
            raise DocumentProcessingException(f"File not found: {file_path}")
        
        file_size = os.path.getsize(file_path)
        if file_size > self.max_file_size:
            raise DocumentProcessingException(
                f"File too large: {file_size} bytes (max: {self.max_file_size})"
            )
        
        if file_size == 0:
            raise DocumentProcessingException("File is empty")
    
    def _detect_file_type(self, file_path: str) -> str:
        """Detect file type from extension and MIME type"""
        extension = Path(file_path).suffix.lower().lstrip('.')
        
        if extension not in self.supported_formats:
            raise DocumentProcessingException(
                f"Unsupported file extension: {extension}"
            )
        
        return extension
    
    async def _process_pdf(self, file_path: str) -> Dict:
        """Process PDF files with OCR fallback for scanned documents"""
        try:
            # Try extracting text normally first
            text_content = []
            metadata = {
                "pages": [],
                "total_pages": 0,
                "has_text": False,
                "is_scanned": False
            }
            
            # Attempt 1: PyPDF2 (fast but limited)
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                metadata["total_pages"] = len(pdf_reader.pages)
                
                for page_num, page in enumerate(pdf_reader.pages, start=1):
                    try:
                        text = page.extract_text()
                        if text and text.strip():
                            metadata["has_text"] = True
                            text_content.append({
                                "page": page_num,
                                "text": text.strip(),
                                "method": "text_extraction"
                            })
                        else:
                            # No text found, might be scanned
                            text_content.append({
                                "page": page_num,
                                "text": "",
                                "method": "none"
                            })
                    except Exception as e:
                        logger.warning(f"Failed to extract text from page {page_num}: {e}")
            
            # Attempt 2: pdfplumber (better for complex layouts)
            if not metadata["has_text"]:
                logger.info("No text found with PyPDF2, trying pdfplumber...")
                with pdfplumber.open(file_path) as pdf:
                    for page_num, page in enumerate(pdf.pages, start=1):
                        text = page.extract_text()
                        if text and text.strip():
                            metadata["has_text"] = True
                            text_content[page_num - 1]["text"] = text.strip()
                            text_content[page_num - 1]["method"] = "pdfplumber"
            
            # Attempt 3: OCR for scanned pages
            if not metadata["has_text"]:
                logger.info("Document appears to be scanned, applying OCR...")
                metadata["is_scanned"] = True
                text_content = await self._ocr_pdf(file_path)
            
            # Clean and attach metadata
            for page_data in text_content:
                page_data["text"] = self._clean_text(page_data["text"])
                metadata["pages"].append({
                    "page": page_data["page"],
                    "char_count": len(page_data["text"]),
                    "word_count": len(page_data["text"].split()),
                    "method": page_data["method"]
                })
            
            return {
                "content": text_content,
                "metadata": metadata,
                "file_type": "pdf",
                "file_path": file_path
            }
            
        except Exception as e:
            logger.error(f"PDF processing failed: {str(e)}")
            raise DocumentProcessingException(f"Failed to process PDF: {str(e)}")
    
    async def _ocr_pdf(self, file_path: str) -> List[Dict]:
        """Apply OCR to PDF pages"""
        try:
            # Convert PDF to images
            images = convert_from_path(
                file_path,
                dpi=settings.OCR_DPI,
                fmt='png'
            )
            
            text_content = []
            
            for page_num, image in enumerate(images, start=1):
                logger.info(f"OCR processing page {page_num}/{len(images)}")
                
                # Try PaddleOCR first (better accuracy)
                if self.paddle_ocr:
                    try:
                        text = await self._paddle_ocr_extract(image)
                        method = "paddle_ocr"
                    except Exception as e:
                        logger.warning(f"PaddleOCR failed: {e}, falling back to Tesseract")
                        text = await self._tesseract_ocr_extract(image)
                        method = "tesseract"
                else:
                    text = await self._tesseract_ocr_extract(image)
                    method = "tesseract"
                
                text_content.append({
                    "page": page_num,
                    "text": text,
                    "method": method
                })
            
            return text_content
            
        except Exception as e:
            logger.error(f"OCR processing failed: {str(e)}")
            raise DocumentProcessingException(f"OCR failed: {str(e)}")
    
    async def _paddle_ocr_extract(self, image: Image.Image) -> str:
        """Extract text using PaddleOCR"""
        import numpy as np
        
        # Convert PIL Image to numpy array
        img_array = np.array(image)
        
        # Run OCR
        result = self.paddle_ocr.ocr(img_array, cls=True)
        
        # Extract text
        text_lines = []
        if result and result[0]:
            for line in result[0]:
                if len(line) >= 2:
                    text_lines.append(line[1][0])
        
        return "\n".join(text_lines)
    
    async def _tesseract_ocr_extract(self, image: Image.Image) -> str:
        """Extract text using Tesseract OCR"""
        try:
            text = pytesseract.image_to_string(
                image,
                lang=settings.TESSERACT_LANG,
                config='--psm 3'
            )
            return text.strip()
        except Exception as e:
            logger.error(f"Tesseract OCR failed: {str(e)}")
            return ""
    
    async def _process_docx(self, file_path: str) -> Dict:
        """Process DOCX/DOC files"""
        try:
            doc = DocxDocument(file_path)
            
            paragraphs = []
            metadata = {
                "total_paragraphs": 0,
                "sections": []
            }
            
            current_section = {
                "title": "Document Start",
                "paragraphs": []
            }
            
            for i, para in enumerate(doc.paragraphs, start=1):
                text = para.text.strip()
                if text:
                    # Detect headings as sections
                    if para.style.name.startswith('Heading'):
                        if current_section["paragraphs"]:
                            metadata["sections"].append(current_section)
                        current_section = {
                            "title": text,
                            "paragraphs": []
                        }
                    else:
                        current_section["paragraphs"].append({
                            "index": i,
                            "text": self._clean_text(text)
                        })
                        paragraphs.append({
                            "paragraph": i,
                            "text": self._clean_text(text),
                            "section": current_section["title"]
                        })
            
            # Add last section
            if current_section["paragraphs"]:
                metadata["sections"].append(current_section)
            
            metadata["total_paragraphs"] = len(paragraphs)
            
            return {
                "content": paragraphs,
                "metadata": metadata,
                "file_type": "docx",
                "file_path": file_path
            }
            
        except Exception as e:
            logger.error(f"DOCX processing failed: {str(e)}")
            raise DocumentProcessingException(f"Failed to process DOCX: {str(e)}")
    
    async def _process_txt(self, file_path: str) -> Dict:
        """Process plain text files"""
        try:
            async with aiofiles.open(file_path, 'r', encoding='utf-8') as file:
                content = await file.read()
            
            # Split into paragraphs
            paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]
            
            formatted_content = [
                {
                    "paragraph": i,
                    "text": self._clean_text(p)
                }
                for i, p in enumerate(paragraphs, start=1)
            ]
            
            metadata = {
                "total_paragraphs": len(paragraphs),
                "char_count": len(content),
                "word_count": len(content.split())
            }
            
            return {
                "content": formatted_content,
                "metadata": metadata,
                "file_type": "txt",
                "file_path": file_path
            }
            
        except Exception as e:
            logger.error(f"TXT processing failed: {str(e)}")
            raise DocumentProcessingException(f"Failed to process TXT: {str(e)}")
    
    async def _process_zip(self, file_path: str) -> Dict:
        """Process ZIP archives (extract and process each file)"""
        try:
            results = []
            
            with zipfile.ZipFile(file_path, 'r') as zip_ref:
                # Extract to temporary directory
                extract_path = os.path.join(settings.PROCESSED_DIR, 'temp_extract')
                os.makedirs(extract_path, exist_ok=True)
                
                zip_ref.extractall(extract_path)
                
                # Process each extracted file
                for filename in zip_ref.namelist():
                    extracted_file = os.path.join(extract_path, filename)
                    
                    if os.path.isfile(extracted_file):
                        try:
                            result = await self.ingest(extracted_file)
                            results.append({
                                "filename": filename,
                                "result": result
                            })
                        except Exception as e:
                            logger.warning(f"Failed to process {filename}: {e}")
            
            return {
                "content": results,
                "metadata": {
                    "total_files": len(results),
                    "archive_type": "zip"
                },
                "file_type": "zip",
                "file_path": file_path
            }
            
        except Exception as e:
            logger.error(f"ZIP processing failed: {str(e)}")
            raise DocumentProcessingException(f"Failed to process ZIP: {str(e)}")
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize extracted text"""
        import re
        
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove special characters but keep punctuation
        text = re.sub(r'[^\w\s.,!?;:()\-\'\"]+', '', text)
        
        # Normalize quotes
        text = text.replace('"', '"').replace('"', '"')
        text = text.replace(''', "'").replace(''', "'")
        
        return text.strip()


# Singleton instance
document_ingester = UniversalDocumentIngester()
