"""
Document text extraction utilities.

Handles extraction of text from various document formats
including PDF and DOCX files for GDPR compliance processing.
"""

import os
from typing import Optional

import PyPDF2
from docx import Document


def extract_text_from_pdf(pdf_path: str) -> str:
    """
    Extract text from PDF documents.
    
    Args:
        pdf_path: Path to the PDF file
        
    Returns:
        Extracted text content
    """
    with open(pdf_path, 'rb') as file:
        reader = PyPDF2.PdfReader(file)
        text = ""
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    return text


def extract_text_from_docx(docx_path: str) -> str:
    """
    Extract text from Word documents (.docx).
    
    Args:
        docx_path: Path to the DOCX file
        
    Returns:
        Extracted text content
    """
    doc = Document(docx_path)
    return "\n".join([para.text for para in doc.paragraphs])


def extract_text_from_file(file_path: str) -> Optional[str]:
    """
    Extract text from a file based on its extension.
    
    Supported formats:
    - PDF (.pdf)
    - Word (.docx)
    - Plain text (.txt)
    
    Args:
        file_path: Path to the file
        
    Returns:
        Extracted text content, or None if format not supported
    """
    _, ext = os.path.splitext(file_path.lower())
    
    if ext == '.pdf':
        return extract_text_from_pdf(file_path)
    elif ext == '.docx':
        return extract_text_from_docx(file_path)
    elif ext == '.txt':
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    else:
        print(f"Unsupported file format: {ext}")
        return None


def extract_text_from_folder(folder_path: str) -> dict:
    """
    Extract text from all supported files in a folder.
    
    Args:
        folder_path: Path to the folder
        
    Returns:
        Dictionary mapping file names to extracted text
    """
    supported_extensions = {'.pdf', '.docx', '.txt'}
    results = {}
    
    for filename in os.listdir(folder_path):
        _, ext = os.path.splitext(filename.lower())
        if ext in supported_extensions:
            file_path = os.path.join(folder_path, filename)
            try:
                text = extract_text_from_file(file_path)
                if text:
                    results[filename] = text
            except Exception as e:
                print(f"Error extracting text from {filename}: {e}")
    
    return results