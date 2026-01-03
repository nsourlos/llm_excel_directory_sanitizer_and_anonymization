"""
GDPR-compliant text anonymization utilities.

Provides regex-based and LLM-based approaches for identifying
and redacting personal data from documents.
"""

import re
from typing import List

import pandas as pd


def anonymize_email(text: str) -> str:
    """Redact email addresses from text."""
    email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    return re.sub(email_pattern, '[REDACTED_EMAIL]', text)


def anonymize_phone(text: str) -> str:
    """Redact phone numbers from text."""
    # International and local phone patterns
    phone_patterns = [
        r'\+?\d{1,3}[-.\s]?\(?\d{2,4}\)?[-.\s]?\d{2,4}[-.\s]?\d{2,9}',  # International
        r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}',  # US format
        r'\d{2,4}[-.\s]?\d{6,8}',  # Simple format
    ]

    def phone_replacer(match):
        s = match.group(0)
        # Avoid redacting years (less than 8 digits)
        digit_count = len(re.findall(r'\d', s))
        if digit_count < 8:
            return s
        return '[REDACTED_PHONE]'
    
    for pattern in phone_patterns:
        text = re.sub(pattern, phone_replacer, text)
    
    return text


def anonymize_names_with_titles(text: str) -> str:
    """Redact names with titles (Mr., Mrs., Dr., etc.)."""
    title_patterns = [
        r'\b(Mr\.|Mrs\.|Ms\.|Dr\.|Prof\.)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
        r'\b(Dhr\.|Mevr\.|Dr\.|Prof\.)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',  # Dutch
    ]
    
    for pattern in title_patterns:
        text = re.sub(pattern, r'\1 [REDACTED_NAME]', text)
    
    return text


def anonymize_addresses(text: str) -> str:
    """Redact physical addresses."""
    address_patterns = [
        r'\d{1,5}\s+[A-Z][a-z]+\s+(Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|'
        r'Lane|Ln|Drive|Dr|Court|Ct|Straat|Laan|Weg)',
        r'\b\d{4,6}\s*[A-Z]{2}\b',  # Postal codes
    ]
    
    for pattern in address_patterns:
        text = re.sub(pattern, '[REDACTED_ADDRESS]', text, flags=re.IGNORECASE)
    
    return text


def anonymize_ids(text: str) -> str:
    """Redact identification numbers (SSN, passport, etc.)."""
    id_patterns = [
        r'\b\d{3}-\d{2}-\d{4}\b',  # SSN format
        r'\b[A-Z]{2}\d{6,9}\b',  # Passport-like format
        r'\bID:?\s*\d{6,12}\b',  # Generic ID
    ]
    
    for pattern in id_patterns:
        text = re.sub(pattern, '[REDACTED_ID]', text, flags=re.IGNORECASE)
    
    return text


def anonymize_ip_addresses(text: str) -> str:
    """Redact IP addresses."""
    ip_pattern = r'\b(?:\d{1,3}\.){3}\d{1,3}\b'
    return re.sub(ip_pattern, '[REDACTED_IP]', text)


def anonymize_urls_with_personal_info(text: str) -> str:
    """Redact URLs that might contain personal information."""
    personal_url_pattern = (
        r'https?://(?:www\.)?(?:linkedin|facebook|twitter|instagram)'
        r'\.com/(?:in/)?[\w\-.]+'
    )
    return re.sub(personal_url_pattern, '[REDACTED_URL]', text, flags=re.IGNORECASE)


def anonymize_text_comprehensive(text: str) -> str:
    """
    Apply all anonymization functions to text.
    This is the main function to use for GDPR compliance.
    
    Args:
        text: Text string to anonymize
    
    Returns:
        Anonymized text string
    """
    if not isinstance(text, str):
        return text
    
    # Apply all anonymization functions in sequence
    text = anonymize_email(text)
    text = anonymize_phone(text)
    text = anonymize_names_with_titles(text)
    text = anonymize_addresses(text)
    text = anonymize_ids(text)
    text = anonymize_ip_addresses(text)
    text = anonymize_urls_with_personal_info(text)
    
    return text


def anonymize_dataframe(
    df: pd.DataFrame, 
    columns_to_anonymize: List[str] = None
) -> pd.DataFrame:
    """
    Anonymize specified columns in a dataframe.
    
    Args:
        df: DataFrame to anonymize
        columns_to_anonymize: List of column names to apply anonymization.
                              Defaults to ['Requested information']
    
    Returns:
        DataFrame with anonymized columns
    """
    if columns_to_anonymize is None:
        columns_to_anonymize = ['Requested information']
    
    df = df.copy()
    
    for col in columns_to_anonymize:
        if col in df.columns:
            df[col] = df[col].apply(anonymize_text_comprehensive)
    
    return df


# LLM-based anonymization prompt (for more complex cases)
ANONYMIZE_SYSTEM_PROMPT = """
You are an expert data privacy assistant specializing in GDPR compliance and PII 
(Personally Identifiable Information) redaction.
"""

ANONYMIZE_USER_PROMPT = """
Please review the text provided below and redact all personal data to ensure full GDPR compliance.

1. Identify and Redact:

Names: Full names, surnames, or usernames of individuals. → Use [REDACTED_NAME]
Contact Info: Phone numbers, email addresses, and fax numbers. → Use [REDACTED_CONTACT]
Locations: Physical addresses, GPS coordinates, or specific landmarks associated with an individual. → Use [REDACTED_LOCATION]
Identifiers: Social security numbers, passport numbers, driver's licenses, or ID numbers. → Use [REDACTED_ID]
Digital Markers: IP addresses, URLs leading to personal profiles, or unique device IDs. → Use [REDACTED_DIGITAL]

2. Redaction Format: Replace every instance of identified personal data with the placeholder [REDACTED]. 
Do not change the surrounding sentence structure, punctuation, or non-private information. 
The goal is to maintain the original document's readability and context.

3. Output: Return only the redacted version of the text.

Examples:

Input: 
"Dear Alice Thompson, thank you for visiting our office at 742 Evergreen Terrace. We have updated your 
profile (user: alicet88) and linked your mobile number +1-555-0432 to your account." 
Output: 
"Dear [REDACTED_NAME], thank you for visiting our office at [REDACTED_LOCATION]. We have updated your 
profile (user: [REDACTED_NAME]) and linked your mobile number [REDACTED_CONTACT] to your account."

Input: 
"The system log recorded a login from IP 192.168.1.45 by Marcus Vane. You can view his LinkedIn profile 
at linkedin.com/in/marcusvane-123 for his professional history." 
Output: 
"The system log recorded a login from IP [REDACTED_DIGITAL] by [REDACTED_NAME]. 
You can view his LinkedIn profile at [REDACTED_DIGITAL] for his professional history."

Text to process: 
{text}
"""