"""
Main entry point for the Information Extraction project.

Usage:
    python main.py --data-folder ./data --output-dir ./output
"""

import os
import sys
import pickle
import asyncio
import argparse
from typing import List, Tuple

import pandas as pd

from src.excel_loader import load_excel_files, extract_bold_rows
from src.cleaners import (
    clean_excel_information_table,
    clean_excel_information_2,
    clean_excel_information_3,
    clean_excel_information_4,
    clean_excel_information_5,
)
from src.llm_processor import batch_generate_folders, create_folder_structure
from src.utils import run_all_validations


def get_cleaning_function_for_index(idx: int) -> str:
    """
    Map DataFrame index to specific cleaning function.
    Matches the explicit cleaning logic from the notebook.
    
    Args:
        idx: Index of the DataFrame in df_list
        
    Returns:
        Name of the cleaning function to use
    """
    # Explicit mapping based on notebook processing:
    # df_list[0] -> clean_excel_information_table (df_1_tab_1)
    # df_list[1] -> clean_excel_information_table (df_1_tab_2)
    # df_list[2] -> clean_excel_information_2 (df_2_tab_1)
    # df_list[3] -> clean_excel_information_3 (df_3_tab_1)
    # df_list[4] -> clean_excel_information_4 (df_4_tab_1)
    # df_list[5] -> clean_excel_information_5 (df_5_tab_1)
    
    cleaning_map = {
        0: "clean_excel_information_table",
        1: "clean_excel_information_table",
        2: "clean_excel_information_2",
        3: "clean_excel_information_3",
        4: "clean_excel_information_4",
        5: "clean_excel_information_5",
    }
    
    return cleaning_map.get(idx, "clean_excel_information_table")


def clean_excel_with_explicit_method(
    df: pd.DataFrame, 
    idx: int,
    excel_files: List[str],
    data_folder: str
) -> Tuple[pd.DataFrame, str]:
    """
    Apply explicit cleaning function based on DataFrame index.
    Matches the notebook's explicit cleaning approach.
    
    Args:
        df: Raw DataFrame
        idx: Index of DataFrame in df_list
        excel_files: List of Excel file names
        data_folder: Path to data folder
        
    Returns:
        Tuple of (cleaned DataFrame, cleaning method name)
    """
    method_name = get_cleaning_function_for_index(idx)
    
    try:
        if method_name == "clean_excel_information_table":
            df_cleaned = clean_excel_information_table(df)
            # Special handling for df_list[1] (df_1_tab_2)
            if idx == 1 and 'Period' in df_cleaned.columns:
                df_cleaned = df_cleaned.drop(columns=['Period'])
                
        elif method_name == "clean_excel_information_2":
            df_cleaned = clean_excel_information_2(df)
            
        elif method_name == "clean_excel_information_3":
            # Extract bold rows for this file
            source_file = df.get('source_file', [''])[0] if 'source_file' in df.columns else ''
            file_idx = next(
                (i for i, f in enumerate(excel_files) if f in str(source_file)), 
                -1
            )
            if file_idx >= 0:
                bold_rows = extract_bold_rows(
                    os.path.join(data_folder, excel_files[file_idx])
                )
                df_cleaned = clean_excel_information_3(df, bold_rows)
            else:
                raise ValueError(f"Could not find source file for bold row extraction")
                
        elif method_name == "clean_excel_information_4":
            df_cleaned = clean_excel_information_4(df)
            
        elif method_name == "clean_excel_information_5":
            df_cleaned = clean_excel_information_5(df)
            
        else:
            raise ValueError(f"Unknown cleaning method: {method_name}")
            
        return df_cleaned, method_name
        
    except Exception as e:
        print(f"Error during cleaning with {method_name}: {e}")
        raise


async def process_dataframes(
    df_list: List[pd.DataFrame],
    excel_files: List[str],
    data_folder: str,
    output_base_dir: str
) -> None:
    """
    Process DataFrames: clean, generate folders, and save results.
    Uses explicit cleaning functions matching notebook behavior.
    
    Args:
        df_list: List of raw DataFrames (should be first 6 sheets)
        excel_files: List of Excel file names
        data_folder: Path to data folder
        output_base_dir: Base output directory
    """
    errors={}
    for idx, df in enumerate(df_list):
        source_file = df.get('source_file', [f'df_{idx}'])[0] if 'source_file' in df.columns else f'df_{idx}'
        source_sheet = df.get('source_sheet', ['sheet'])[0] if 'source_sheet' in df.columns else 'sheet'
        
        df_name = f"{os.path.splitext(source_file)[0]}_{source_sheet}"
        print(f"\n{'=' * 60}")
        print(f"Processing: {df_name} (df_list[{idx}])")
        print(f"{'=' * 60}")
        
        # Clean the DataFrame using explicit method
        try:
            df_cleaned, method = clean_excel_with_explicit_method(df, idx, excel_files, data_folder)
            print(f"Cleaning method used: {method}")
        except Exception as e:
            print(f"Error cleaning {df_name}: {e}")
            continue
        
        # Validate
        try:
            validation_passed = run_all_validations(df_cleaned, df_name=df_name)
        except Exception as e:
            print(f"Validation error for {df_name}: {e}")
            validation_passed = False
        
        # Generate folders using LLM
        output_dir = os.path.join(output_base_dir, df_name)
        try:
            results = await batch_generate_folders(df_cleaned)
            error_folders = create_folder_structure(results, df_cleaned, output_dir=output_dir)
            errors[df_name] = error_folders
        except Exception as e:
            print(f"Error generating folders for {df_name}: {e}")
            continue
        
        # Save results as pickle
        try:
            os.makedirs(output_dir, exist_ok=True)
            pickle_path = os.path.join(output_dir, f"results_{df_name}.pkl")
            with open(pickle_path, "wb") as f:
                pickle.dump(results, f)
            print(f"Results saved to: {pickle_path}")
        except Exception as e:
            print(f"Error saving results for {df_name}: {e}")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Extract information from Excel files and create folder structures."
    )
    parser.add_argument(
        "--data-folder",
        type=str,
        default="./data",
        help="Path to folder containing Excel files"
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="./output",
        help="Base output directory for generated folders"
    )
    
    args = parser.parse_args()
    
    # Resolve paths
    data_folder = os.path.abspath(args.data_folder)
    output_dir = os.path.abspath(args.output_dir)
    
    print(f"Data folder: {data_folder}")
    print(f"Output directory: {output_dir}")
    
    # Check data folder exists
    if not os.path.exists(data_folder):
        print(f"Error: Data folder does not exist: {data_folder}")
        sys.exit(1)
    
    # Create output directory
    os.makedirs(output_dir, exist_ok=True)
    
    # Load Excel files
    print("\nLoading Excel files...")
    df_list, excel_files = load_excel_files(data_folder)
    
    if not df_list:
        print("No Excel files found or no visible sheets to process.")
        sys.exit(1)
    
    # Process only first 6 DataFrames (matching notebook's explicit cleaning)
    # Notebook processes: df_1_tab_1, df_1_tab_2, df_2_tab_1, df_3_tab_1, df_4_tab_1, df_5_tab_1
    df_list_to_process = df_list[:6]
    
    if len(df_list) < 6:
        print(f"Warning: Expected 6 sheets but only found {len(df_list)}. Processing available sheets.")
    elif len(df_list) > 6:
        print(f"Note: Found {len(df_list)} sheets. Processing first 6 (matching notebook behavior).")
    
    print(f"\nProcessing {len(df_list_to_process)} sheets...")
    asyncio.run(process_dataframes(df_list_to_process, excel_files, data_folder, output_dir))
    
    print("\n" + "=" * 60)
    print("Processing complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()