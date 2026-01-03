"""
Information Extraction from Excel Files

A solution for extracting structured information from M&A document requests
and creating organized folder structures with GDPR compliance.
"""

from .excel_loader import load_excel_files
from .cleaners import (
    clean_excel_information_table,
    clean_excel_information_2,
    clean_excel_information_3,
    clean_excel_information_4,
    clean_excel_information_5,
    forward_fill,
)
from .llm_processor import (
    FolderMetadata,
    process_row,
    batch_generate_folders,
    create_folder_structure,
)
from .anonymizer import (
    anonymize_text_comprehensive,
    anonymize_dataframe,
)
from .document_extractor import (
    extract_text_from_pdf,
    extract_text_from_docx,
)
from .utils import (
    setup_logging,
    move_log_to_output_folder,
    validate_folder_name,
    validate_dataframe_structure,
    run_all_validations,
)

__version__ = "1.0.0"
__all__ = [
    "load_excel_files",
    "clean_excel_information_table",
    "clean_excel_information_2",
    "clean_excel_information_3",
    "clean_excel_information_4",
    "clean_excel_information_5",
    "forward_fill",
    "FolderMetadata",
    "process_row",
    "batch_generate_folders",
    "create_folder_structure",
    "anonymize_text_comprehensive",
    "anonymize_dataframe",
    "extract_text_from_pdf",
    "extract_text_from_docx",
    "setup_logging",
    "move_log_to_output_folder",
    "validate_folder_name",
    "validate_dataframe_structure",
    "run_all_validations",
]