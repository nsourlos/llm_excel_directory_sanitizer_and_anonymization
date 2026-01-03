"""
Data cleaning functions for different Excel formats.

Each clean_excel_* function handles a specific Excel structure
commonly found in M&A document requests.
"""

import re
from typing import Dict

import pandas as pd
import numpy as np


def forward_fill(df: pd.DataFrame) -> pd.DataFrame:
    """
    Forward fill 'Sector' and 'Area' columns after the first non-empty string.
    Also drops rows where 'Requested information' is empty.
    
    Args:
        df: DataFrame with Sector, Area, and Requested information columns
        
    Returns:
        DataFrame with forward-filled Sector/Area columns
    """
    # Forward fill 'Sector' and 'Area' columns after the first non-empty string
    for col in ['Sector', 'Area']:
        if col in df.columns:
            first_non_empty_idx = df.index[df[col].astype(str).str.strip() != '']
            if len(first_non_empty_idx) > 0:
                start_idx = first_non_empty_idx[0]
                # Only forward fill from first non-empty cell
                # Set empty above first to "" to avoid backfill
                df.loc[:start_idx-1, col] = ""
                df.loc[start_idx:, col] = df.loc[start_idx:, col].replace("", np.nan)
                df[col] = df[col].ffill()

    # Drop rows where 'Requested information' is an empty string, then reset index
    df = df[df['Requested information'].astype(str).str.strip() != ""].reset_index(drop=True)

    return df


def clean_excel_information_table(df: pd.DataFrame) -> pd.DataFrame:
    """
    Clean Excel format with Section, No., Area, Requested information columns.
    Handles the standard M&A request list format.
    
    Args:
        df: Raw DataFrame from Excel
        
    Returns:
        Cleaned DataFrame with standardized columns
    """
    # Drop indices column
    df = df.drop(df.columns[0], axis=1)

    # Drop rows for which all columns with 'Unnamed' in their name are nan
    unnamed_cols = [col for col in df.columns if 'Unnamed' in str(col)]
    # We use how='all' to ensure it only drops if every 'Unnamed' column in that row is empty
    if unnamed_cols:
        df = df.dropna(subset=unnamed_cols, how='all')

    # Drop the first few rows
    if any(pd.isna(x) for x in df.iloc[3].values.tolist()): #This is for second tab 
        df = df.iloc[4:]
    else:
        df = df.iloc[3:]

    # Rename the columns using the first row as the new header
    try:
        new_header = df.iloc[0].values.tolist()
        df = df[1:]
        df.columns = new_header
    except Exception as e:
        print(f"Error in renaming columns: {e}")

    # If Comment header has only nan, drop it
    if 'Comment' in df.columns and df['Comment'].isna().all():
        df = df.drop(columns=['Comment'])

    # Replace nan in Section, Area, Period Priority and Status columns with empty string
    try:
        for col in ['Section', 'Area', 'Period', 'Priority', 'Status']:
            if col in df.columns:
                df[col] = df[col].fillna('')
    except Exception as e:
        print(f"Error in replacing nan values with empty string: {e}")

    # Drop rows where Area is empty
    if 'Area' in df.columns:
        df = df[df['Area'].fillna('').str.strip() != '']

    # Reset the index to start from 1 instead of 0
    df.index = range(1, len(df) + 1)

    # If the index is the same as the "No." column, drop the "No." column
    if 'No.' in df.columns:
        # Compare as string, ignoring possible nan or type issues
        same_index = all(str(idx) == str(val) for idx, val in zip(df.index, df['No.']))
        if same_index:
            df = df.drop(columns=['No.'])

    # If the 'Section' column is empty, and if the above and below value of it is the same,
    # fill the same value in the empty spot too
    if 'Section' in df.columns:
        mask = (df['Section'] == '') & (df['Section'].shift(1) == df['Section'].shift(-1))
        df.loc[mask, 'Section'] = df['Section'].shift(1)[mask]

    # Drop 'Status' column if it exists
    if 'Status' in df.columns:
        df = df.drop(columns=['Status'])

    # Rename the last two columns to 'source_file' and 'source_sheet'
    if len(df.columns) >= 2:
        df.columns.values[-2] = 'source_file'
        df.columns.values[-1] = 'source_sheet'

    # Rename 'Section' column to 'Sector' if it exists
    if 'Section' in df.columns:
        df = df.rename(columns={'Section': 'Sector'})

    df = df.reset_index(drop=True)

    return df


def clean_excel_information_2(df: pd.DataFrame) -> pd.DataFrame:
    """
    Clean Excel format with Roman numeral sections (IV. ASSETS) and 
    letter areas (A. Real Estate).
    
    Args:
        df: Raw DataFrame from Excel
        
    Returns:
        Cleaned DataFrame with Sector, Area, Requested information columns
    """
    processed_data = []
    
    current_section = ""
    current_area = ""

    for index, row in df.iterrows():
        text = str(row.iloc[0]).strip()
        
        # Match Section: IV. ASSETS
        section_match = re.match(r'^([IVXLCDM]+\.)\s+(.*)', text)
        if section_match and text.isupper():
            current_section = section_match.group(2)
            current_area = current_section.capitalize()  # Default Area is the Section name
            continue

        # Match Area: A. Real Estate
        area_match = re.match(r'^([A-Z]\.)\s+(.*)', text)
        if area_match:
            current_area = area_match.group(2)
            continue

        # Match Requested Info: 6. Delegations...
        info_match = re.match(r'^(\d+\.)\s+(.*)', text)
        if info_match:
            last_info = info_match.group(2)
            processed_data.append({
                "Sector": current_section,
                "Area": current_area,
                "Requested information": last_info
            })
            continue

        # Match Sub-points: a. the country...
        sub_point_match = re.match(r'^([a-z]\.)\s+(.*)', text)
        if sub_point_match and processed_data:
            # Append the sub-point to the last added 'Requested Info'
            processed_data[-1]["Requested information"] += f" {text}"

    df_result = pd.DataFrame(processed_data)
    df_result = df_result.reset_index(drop=True)
    return df_result


def clean_excel_information_3(df: pd.DataFrame, bold_rows: Dict[int, list]) -> pd.DataFrame:
    """
    Clean Excel format where bold rows indicate section/area headers.
    
    Args:
        df: Raw DataFrame from Excel
        bold_rows: Dictionary of bold row indices from extract_bold_rows()
        
    Returns:
        Cleaned DataFrame with Sector, Area, Requested information columns
    """
    df_cleaned = df.dropna(axis=1, how='all')

    cols_to_drop = ['Column2', 'Column3', 'Column4', 'Column5']
    df_cleaned = df_cleaned.drop(columns=[c for c in cols_to_drop if c in df_cleaned.columns])

    # Assume 'Column1' is the source text we want to split
    source_col = 'Column1'

    # Create the 'Sector' column - Contains value from Column1 if index is in bold_rows
    df_cleaned['Sector'] = np.where(
        df_cleaned.index.isin(bold_rows.keys()), 
        df_cleaned[source_col].replace(np.nan, '', inplace=False), 
        ''
    )

    # Create the 'Requested information' column - Contains value from Column1 if NOT in bold_rows
    df_cleaned['Requested information'] = np.where(
        ~df_cleaned.index.isin(bold_rows.keys()), 
        df_cleaned[source_col], 
        ''
    )

    # Reorder columns
    cols = df_cleaned.columns.tolist()
    new_order = ['Sector', 'Requested information'] + [
        c for c in cols if c not in ['Sector', 'Requested information', source_col]
    ]
    df_cleaned = df_cleaned[new_order]

    # Split 'Sector' into 'Sector' (uppercase) and 'Area' (non-uppercase)
    mask = df_cleaned['Sector'].apply(
        lambda x: isinstance(x, str) and x.isupper() and x.strip() != ""
    )

    # Split 'Sector' column into 'Sector' (where mask is True, else empty) and 'Area' (where mask is False, else empty)
    df_cleaned['Area'] = np.where(~mask, df_cleaned['Sector'], '')
    df_cleaned['Sector'] = np.where(mask, df_cleaned['Sector'], '')

    # Move 'Area' column to be right after 'Sector'
    cols = df_cleaned.columns.tolist()
    if 'Area' in cols and 'Sector' in cols:
        cols.remove('Area')
        sector_idx = cols.index('Sector')
        cols = cols[:sector_idx + 1] + ['Area'] + cols[sector_idx + 1:] # Insert 'Area' just after 'Sector'
        df_cleaned = df_cleaned[cols]

    df_cleaned = forward_fill(df_cleaned)

    return df_cleaned


def clean_excel_information_4(df: pd.DataFrame) -> pd.DataFrame:
    """
    Clean Excel format with single letter section markers (A, B, C, D).
    
    Args:
        df: Raw DataFrame from Excel
        
    Returns:
        Cleaned DataFrame with Sector, Requested information columns
    """
    df = df.dropna(axis=1, how='all')
    
    # Delete the first rows until a row without any NaN is met
    first_full_row = df.dropna(axis=1, how='all').notna().all(axis=1).idxmax()
    df_cleaned = df.loc[first_full_row + 1:]  # Also delete the column headers row

    # Keep the first two and last two columns
    if df_cleaned.shape[1] >= 4:
        cols = df_cleaned.columns
        new_cols = list(cols[:2]) + list(cols[-2:])
        df_cleaned = df_cleaned[new_cols]

    # Identify rows where the first column is a single uppercase letter
    first_col = df_cleaned.columns[0]
    second_col = df_cleaned.columns[1]

    def is_single_letter(val):
        if isinstance(val, str):
            return bool(re.fullmatch(r"[A-Z]", val.strip()))
        return False

    mask = df_cleaned[first_col].apply(is_single_letter)

    # Create 'Sector' column
    df_cleaned['Sector'] = df_cleaned[second_col].where(mask, "")

    # Remove these values from the second column to avoid duplication
    df_cleaned.loc[mask, second_col] = ""

    # Rename the second column to 'Requested information'
    df_cleaned = df_cleaned.rename(columns={second_col: "Requested information"})

    # Drop the first column
    df_cleaned = df_cleaned.drop(df_cleaned.columns[0], axis=1)

    # Move 'Sector' column to be the first column
    sector_col = df_cleaned.pop('Sector')
    df_cleaned.insert(0, 'Sector', sector_col)

    # Reset indices
    df_cleaned = df_cleaned.reset_index(drop=True)
    df_cleaned = forward_fill(df_cleaned)

    return df_cleaned


def clean_excel_information_5(df: pd.DataFrame) -> pd.DataFrame:
    """
    Clean Excel format with hierarchical numbering (1, 1.1, 1.1.1, etc.).
    
    Args:
        df: Raw DataFrame from Excel
        
    Returns:
        Cleaned DataFrame with Sector, Area, Requested information columns
    """
    # Drop the third column
    df_cleaned = df.drop(df.columns[2], axis=1)

    first_col = df_cleaned.columns[0]
    second_col = df_cleaned.columns[1]

    def is_integer(val):
        if isinstance(val, (int, float)):
            return float(val).is_integer()
        if isinstance(val, str) and re.fullmatch(r"\d+", val.strip()):
            return True
        return False

    def is_one_decimal(val):
        if isinstance(val, (int, float)):
            s = str(val)
        elif isinstance(val, str):
            s = val.strip()
        else:
            return False
        return bool(re.fullmatch(r"\d+\.\d", s))

    # Create 'Sector' column - value from second column where first col is integer
    df_cleaned['Sector'] = df_cleaned[second_col].where(
        df_cleaned[first_col].apply(is_integer), ""
    )

    # Create 'Area' column - value from second column where first col is x.y
    df_cleaned['Area'] = df_cleaned[second_col].where(
        df_cleaned[first_col].apply(is_one_decimal), ""
    )

    # Replace used values from the second column with empty string
    mask_sector = df_cleaned[first_col].apply(is_integer)
    mask_area = df_cleaned[first_col].apply(is_one_decimal)
    df_cleaned.loc[mask_sector | mask_area, second_col] = ""

    # Drop rows until the row where 'Sector' column has a non-empty value
    first_sector_idx = df_cleaned.index[df_cleaned['Sector'] != ""].tolist()
    if first_sector_idx:
        df_cleaned = df_cleaned.loc[first_sector_idx[0]:].reset_index(drop=True)
    else:
        df_cleaned = df_cleaned.reset_index(drop=True) # If no non-empty 'Sector', keep dataframe unchanged

    # Drop the first column
    df_cleaned = df_cleaned.drop(df_cleaned.columns[0], axis=1)

    # Rename the first column to 'Requested information' and replace NaN with empty strings
    df_cleaned.rename(columns={df_cleaned.columns[0]: 'Requested information'}, inplace=True)
    df_cleaned['Requested information'] = df_cleaned['Requested information'].fillna("")

    # Change order of columns: first 'Sector', second 'Area', then the rest
    col_order = ['Sector', 'Area'] + [
        col for col in df_cleaned.columns if col not in ['Sector', 'Area']
    ]
    df_cleaned = df_cleaned[col_order]

    # Delete rows where the first 3 columns are all empty
    first_three_cols = df_cleaned.columns[:3]
    df_cleaned = df_cleaned[
        ~(df_cleaned[first_three_cols].apply(lambda x: x.str.strip() == '', axis=1).all(axis=1))
    ]

    # Reset indices
    df_cleaned = df_cleaned.reset_index(drop=True)
    df_cleaned = forward_fill(df_cleaned)

    return df_cleaned