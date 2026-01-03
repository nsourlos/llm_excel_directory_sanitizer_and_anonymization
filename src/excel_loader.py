"""
Excel file loading and sheet filtering utilities.

Handles loading Excel files (.xlsx and .xls), filtering hidden sheets,
and reading visible sheets into pandas DataFrames.
"""

import os
import warnings
from typing import List, Dict, Tuple

import pandas as pd
import openpyxl
import xlrd

# Filter out the specific UserWarning from openpyxl
warnings.filterwarnings('ignore', category=UserWarning, module='openpyxl')


def get_visible_sheets(file_path: str) -> List[str]:
    """
    Get list of visible (non-hidden) sheet names from an Excel file.
    
    Args:
        file_path: Path to the Excel file
        
    Returns:
        List of visible sheet names
    """
    visible_sheets = []
    
    if file_path.endswith('.xlsx'):
        # Use openpyxl for modern files
        wb = openpyxl.load_workbook(file_path, read_only=True)
        visible_sheets = [s.title for s in wb.worksheets if s.sheet_state == 'visible']
        wb.close()
        
    elif file_path.endswith('.xls'):
        # Use xlrd for old files
        wb = xlrd.open_workbook(file_path, formatting_info=True)
        # In xlrd, visibility 0 = visible, 1 = hidden, 2 = very hidden
        visible_sheets = [s.name for s in wb.sheets() if s.visibility == 0]
    
    return visible_sheets


def load_excel_files(data_folder: str) -> Tuple[List[pd.DataFrame], List[str]]:
    """
    Load all Excel files from a folder, filtering out hidden sheets.
    
    Args:
        data_folder: Path to folder containing Excel files
        
    Returns:
        Tuple of (list of DataFrames, list of file names)
    """
    # Get the list of Excel files in the directory
    excel_files = [f for f in os.listdir(data_folder) 
                   if f.endswith('.xlsx') or f.endswith('.xls')]
    excel_files.sort()  # Sort the files by name
    
    print(f"Files in the data folder: {excel_files}")
    
    df_list = []
    
    for file in excel_files:
        file_path = os.path.join(data_folder, file)
        
        # Get visible sheets only
        visible_sheets = get_visible_sheets(file_path)
        
        if not visible_sheets:
            print(f"Warning: No visible sheets found in {file}")
            continue
        
        # Read only the visible sheets into Pandas
        df_dict = pd.read_excel(file_path, sheet_name=visible_sheets)
        
        for sheet_name, df_file in df_dict.items():
            df_file['source_file'] = file
            df_file['source_sheet'] = sheet_name
            df_list.append(df_file)
    
    print(f"Total number of sheets loaded: {len(df_list)}")
    
    return df_list, excel_files


def extract_bold_rows(file_path: str) -> Dict[int, list]:
    """
    Extract rows that contain bold text from an Excel file.
    Used for identifying section headers in certain Excel formats.
    
    Args:
        file_path: Path to the Excel file (.xlsx only)
        
    Returns:
        Dictionary mapping row index to row values for bold rows
    """
    wb = openpyxl.load_workbook(file_path, data_only=True)
    ws = wb.active
    
    results = {}
    
    for index, row in enumerate(ws.iter_rows()):
        is_row_bold = False
        row_values = [cell.value for cell in row]
        
        for cell in row:
            # Check for Bold (if the whole cell is bold)
            if cell.font and cell.font.bold:
                is_row_bold = True
                break
        
        if is_row_bold:
            if index - 1 < 0:
                continue
            # -1 since it counts the column headers as well
            results[index - 1] = row_values
    
    wb.close()
    return results


def print_unique_values(df_list: List[pd.DataFrame], index: int) -> pd.DataFrame:
    """
    Print unique values for each column in a DataFrame.
    Useful for manual inspection of data structure.
    
    Args:
        df_list: List of DataFrames
        index: Index of DataFrame to inspect
        
    Returns:
        The inspected DataFrame
    """
    df = df_list[index]
    for col in df.columns:
        print(f"Unique values for {col}:")
        print(df[col].unique(), "\n")
    
    return df