import re
import unicodedata


def clean_resume_text(text: str) -> str:
    """
    Cleans raw resume text:
    - Normalizes unicode characters
    - Normalizes line breaks (CRLF -> LF)
    - Replaces tabs with spaces
    - Collapses multiple horizontal spaces
    - Removes non-printable control characters
    - Collapses 3+ consecutive newlines into 2
    - Preserves emails, phone numbers, URLs, and programming terms (C++, C#, .NET, etc.)
    """
    if not text:
        return ""

    # Normalize unicode (e.g., smart quotes, non-breaking spaces)
    text = unicodedata.normalize("NFKD", text)

    # Normalize line breaks
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Replace horizontal tabs and weird spaces with regular space
    text = re.sub(r"[\t\f\v]", " ", text)

    # Remove non-printable control characters (except newline)
    text = re.sub(r"[\x00-\x09\x0b-\x1f\x7f-\x9f]", "", text)

    # Collapse multiple horizontal spaces on the same line
    text = re.sub(r"[ ]{2,}", " ", text)

    # Clean lines and remove repeated blank lines
    lines = [line.strip() for line in text.split("\n")]
    cleaned_lines = []
    blank_counter = 0

    for line in lines:
        if not line:
            blank_counter += 1
            if blank_counter <= 1:
                cleaned_lines.append("")
        else:
            blank_counter = 0
            cleaned_lines.append(line)

    cleaned_text = "\n".join(cleaned_lines).strip()
    return cleaned_text

