"""
Utility functions for logging, validation, and path handling.
"""

import os
import re
import logging
import shutil
from datetime import datetime
from typing import Tuple, List

import pandas as pd

#Logging not used for now
def setup_logging(base_output_dir: str = None) -> logging.Logger:
    """
    Initialize logging at the beginning of script.
    Creates a log file in the logs directory.
    
    Args:
        base_output_dir: Base directory for logs (defaults to current directory)
        
    Returns:
        Configured logger object
    """
    if base_output_dir is None:
        base_output_dir = os.getcwd()
    
    # Create logs directory if it doesn't exist
    logs_dir = os.path.join(base_output_dir, "logs")
    os.makedirs(logs_dir, exist_ok=True)
    
    # Create log filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_filename = f"excel_processing_{timestamp}.log"
    log_path = os.path.join(logs_dir, log_filename)
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_path, encoding='utf-8'),
            logging.StreamHandler()  # Also print to console
        ]
    )
    
    logger = logging.getLogger(__name__)
    logger.info("=" * 60)
    logger.info("Excel Processing Started")
    logger.info(f"Timestamp: {datetime.now().isoformat()}")
    logger.info("=" * 60)
    
    # Store log path for later moving
    logger.temp_log_path = log_path
    logger.log_filename = log_filename
    
    return logger


def move_log_to_output_folder(logger: logging.Logger, output_dir: str) -> None:
    """
    Move the log file to the created output folder after processing.
    
    Args:
        logger: Logger object with temp_log_path attribute
        output_dir: Target directory for the log file
    """
    try:
        # Ensure output directory exists
        os.makedirs(output_dir, exist_ok=True)
        
        # Close all handlers to release the file
        for handler in logger.handlers[:]:
            handler.close()
            logger.removeHandler(handler)
        
        # Move log file
        final_log_path = os.path.join(output_dir, logger.log_filename)
        shutil.move(logger.temp_log_path, final_log_path)
        
        # Re-setup logger to continue logging to new location
        file_handler = logging.FileHandler(final_log_path, encoding='utf-8')
        file_handler.setFormatter(
            logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        )
        logger.addHandler(file_handler)
        
        logger.info(f"Log file moved to: {final_log_path}")
        
    except Exception as e:
        print(f"Error moving log file: {e}")


def validate_folder_name(folder_name: str) -> str:
    """
    Validate and clean folder name for Windows compatibility.
    Remove invalid characters and ensure proper length.
    
    Args:
        folder_name: Raw folder name string
    
    Returns:
        Cleaned folder name safe for Windows
    """
    if not folder_name or not isinstance(folder_name, str):
        return "Unknown"
    
    # Remove invalid Windows characters: < > : " | ? * and control characters
    invalid_chars = r'[<>:"|?*\x00-\x1f]'
    cleaned = re.sub(invalid_chars, '_', folder_name)
    
    # Replace multiple consecutive underscores/slashes
    cleaned = re.sub(r'_+', '_', cleaned)
    cleaned = re.sub(r'/+', '/', cleaned)
    
    # Remove leading/trailing slashes and underscores
    cleaned = cleaned.strip('/_')
    
    # Ensure not too long (Windows path limit is 260, leave room for full path)
    max_length = 200
    if len(cleaned) > max_length:
        cleaned = cleaned[:max_length].rstrip('/_')
    
    # Ensure not empty
    if not cleaned:
        cleaned = "Unknown"

    if folder_name != cleaned:
        print(f"Old folder name: {folder_name} transformed to: {cleaned}")
    
    return cleaned


def validate_dataframe_structure(
    df: pd.DataFrame, 
    df_name: str = "DataFrame"
) -> Tuple[bool, List[str]]:
    """
    Validate cleaned dataframe structure and report issues.
    
    Args:
        df: DataFrame to validate
        df_name: Name for logging purposes
        
    Returns:
        Tuple of (is_valid, issues_list)
    """
    issues = []
    
    # Check required columns
    required_columns = ['Sector', 'Requested information']
    missing_cols = set(required_columns) - set(df.columns)
    if missing_cols:
        issues.append(f"[{df_name}] Missing required columns: {missing_cols}")
    
    # Check for empty Sectors
    if 'Sector' in df.columns:
        empty_sectors = df[df['Sector'].astype(str).str.strip() == ''].index.tolist()
        if empty_sectors:
            preview = empty_sectors[:10]
            suffix = '...' if len(empty_sectors) > 10 else ''
            issues.append(f"[{df_name}] Empty Sectors at rows: {preview}{suffix}")
    
    # Check for empty Requested information
    if 'Requested information' in df.columns:
        empty_requests = df[
            df['Requested information'].astype(str).str.strip() == ''
        ].index.tolist()
        if empty_requests:
            issues.append(f"[{df_name}] Empty Requested information at rows: {empty_requests}")
    
    # Check for very long text (might cause issues)
    if 'Requested information' in df.columns:
        long_requests = df[
            df['Requested information'].astype(str).str.len() > 5000
        ].index.tolist()
        if long_requests:
            issues.append(
                f"[{df_name}] Very long requests (>5000 chars) at rows: {long_requests}"
            )
    
    is_valid = len(issues) == 0
    return is_valid, issues


def run_all_validations(df: pd.DataFrame, df_name: str = "DataFrame") -> bool:
    """
    Run all validation checks and print results.
    
    Args:
        df: DataFrame to validate
        df_name: Name for logging purposes
        
    Returns:
        True if all validations pass, False otherwise
    """
    print(f"\n{'=' * 60}")
    print(f"Validation Report for: {df_name}")
    print(f"{'=' * 60}")
    
    all_valid = True
    
    # Structure validation
    is_valid, issues = validate_dataframe_structure(df, df_name)
    if not is_valid:
        all_valid = False
        print("\n❌ Structure Validation Failed:")
        for issue in issues:
            print(f"  - {issue}")
    else:
        print("\n✅ Structure Validation Passed")
    
    # Summary statistics
    print(f"\nSummary Statistics:")
    print(f"  Total rows: {len(df)}")
    print(f"  Unique sectors: {df['Sector'].nunique() if 'Sector' in df.columns else 'N/A'}")
    if 'folder_path' in df.columns:
        print(f"  Unique folder paths: {df['folder_path'].nunique()}")
    
    print(f"{'=' * 60}\n")
    
    return all_valid