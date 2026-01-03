"""
LLM processing for folder structure generation.

Uses LiteLLM with structured outputs (Pydantic) to generate
semantically meaningful folder names from document requests.
"""

import os
import asyncio
from typing import List, Tuple, Optional

import pandas as pd
import litellm
from pydantic import BaseModel
from tqdm.asyncio import tqdm as tqdm_asyncio
from dotenv import load_dotenv

from .utils import validate_folder_name

# Load environment variables
load_dotenv('env')

litellm.suppress_debug_info = True

class FolderMetadata(BaseModel):
    """Structure for folder metadata from LLM."""
    section: str        # e.g., "Financial", "Legal"
    folder_name: str    # A concise name like "Shareholder_Structure"
    description: str    # The full summary for the description.txt file


# Default model - can be overridden via environment variable
DEFAULT_MODEL = "gpt-5-nano"


async def process_row(
    index: int, 
    section: str, 
    area: str, 
    request_text: str, 
    sem: asyncio.Semaphore,
    model: str = DEFAULT_MODEL
) -> Tuple[int, Optional[FolderMetadata]]:
    """
    Process a single row with proper async handling and rate limiting.
    
    Args:
        index: Row index
        section: Section/Sector value
        area: Area value
        request_text: The document request text
        sem: Semaphore for rate limiting
        model: LLM model to use
        
    Returns:
        Tuple of (index, FolderMetadata or None)
    """
    async with sem:  # Acquire semaphore before making API call
        prompt = (
            f"Section: {section}\n"
            f"Area: {area}\n"
            f"Request: {request_text}\n"
            "Generate a JSON object with a section and a concise folder name.\n"
            "Example of domains that might be on filename are Legal, Finance, and Tax, "
            "though other domains may also be involved.\n"
            "The folder name should be a valid folder name and should not contain any "
            "special characters (e.g. {, *, ?, etc.) or spaces.\n"
            "The final folder name should be a Windows compatible folder name, "
            "separated with / between the subfolder names.\n"
            "If Section and/or Area are present and are relevant, make sure that you include "
            "their values (properly formatted without spaces/special characters) in the "
            "folder/subfolder names.\n"
            "Only add one extra folder after those. \n"
            "That folder should be coincise and have 5-6 words max (and preferably shorter). \n"
            "The final folder name should consists of a maximum of 2 subfolders. \n"
            "If data are given in a language different than English, main domains should "
            "also be named based on the provided language."
        )
        
        # Add retry logic
        max_retries = 2
        for attempt in range(max_retries):
            try:
                response = await litellm.acompletion(
                    model=model,
                    messages=[
                        {
                            "role": "system", 
                            "content": "You are a file organization assistant. "
                                       "Always output JSON matching the schema."
                        },
                        {"role": "user", "content": prompt}
                    ],
                    response_format=FolderMetadata,
                    api_key=os.getenv("OPENAI_API_KEY"),
                    timeout=60
                )
                
                # Parse the structured output
                content = response.choices[0].message.content
                metadata = FolderMetadata.model_validate_json(content)
                # Validate folder name (after getting LLM response)
                metadata.folder_name = validate_folder_name(metadata.folder_name)
                
                return (index, metadata)
            
            except Exception as e:
                # Check if we have attempts left
                if attempt == 0:
                    wait_time = 5
                    print(f"Attempt {attempt + 1} failed for row {index}: {e}. Retrying in {wait_time}s...")
                    await asyncio.sleep(wait_time)
                else:
                    # FAILURE: Exhausted all retries
                    print(f"Final failure after {max_retries} attempts for row {index}: {e}")
                    return (index, None)

async def batch_generate_folders(
    dataframe: pd.DataFrame,
    max_concurrent: int = 200,
    model: str = DEFAULT_MODEL
) -> List[Tuple[int, Optional[FolderMetadata]]]:
    """
    Coordinates the parallel processing of the entire DataFrame.
    
    Args:
        dataframe: DataFrame with Sector, Area, Requested information columns
        max_concurrent: Maximum concurrent API calls
        model: LLM model to use
        
    Returns:
        List of (index, FolderMetadata) tuples
    """
    # Create semaphore to limit concurrent API calls
    sem = asyncio.Semaphore(max_concurrent)
    
    print(f"Starting async processing for {len(dataframe)} rows "
          f"with max {max_concurrent} concurrent calls...")
    
    # Create all tasks upfront
    tasks = []
    for index, row in dataframe.iterrows():
        try:
            period = row.get('Period', '')
            if pd.notna(period) and period:
                request_with_period = row['Requested information'] + f" for period {period}"
            else:
                request_with_period = row['Requested information']
        except Exception:
            request_with_period = row['Requested information']
        
        area = row.get('Area', '')
        
        tasks.append(
            process_row(index, row['Sector'], area, request_with_period, sem, model)
        )
    
    # Run all tasks in parallel with progress tracking
    results = []
    
    for coro in tqdm_asyncio.as_completed(tasks, total=len(tasks), desc="LLM Calls Progress"):
        result = await coro
        results.append(result)
    
    # Sort results by index to maintain original order
    results.sort(key=lambda x: x[0])
    
    return results


def create_folder_structure(
    results: List[Tuple[int, Optional[FolderMetadata]]],
    dataframe: pd.DataFrame,
    output_dir: str = "Excel_project"
) -> dict:
    """
    Create folder structure from LLM results.
    
    Args:
        results: List of (index, FolderMetadata) tuples from batch_generate_folders
        dataframe: Original DataFrame (for counting)
        output_dir: Base output directory
        
    Returns:
        A dictionary with the keys the indices of errors and values the error messages        
    """
    folder_count = 0
    no_folders={}
    for index, metadata in results:
        if metadata:
            target_path = os.path.join(output_dir, metadata.folder_name)
            
            if os.path.exists(target_path):
                print(f"Folder of index {index} already exists: {target_path}")
                print(f"Output data for that folder is {results[index]}\n")
            else:
                try:
                    os.makedirs(target_path, exist_ok=True)
                except Exception as e:
                    print("Couldn't create folder at index", index, 'with error',e)
                    no_folders[index] = str(e)
            
            # Write description file
            desc_filename = f"description_{index}.txt"

            try:
                desc_path = os.path.join(target_path, desc_filename)
                with open(desc_path, "w", encoding='utf-8') as f:
                    f.write(metadata.description)
            except Exception as e:
                print("Couldn't not save txt file at index", index, "with error", e)
            
            folder_count += 1
        else:
            print(f"No directory was created since no metadata found for index: {index}")
    
    print(f"\nDirectory structure generation complete for {len(results)} LLM calls. "
          f"Created {folder_count}/{len(dataframe)} folders for directory {output_dir} \n")
    
    return no_folders