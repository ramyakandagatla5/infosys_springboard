import os
from fastapi import HTTPException, status
from pypdf import PdfReader


def extract_text_from_pdf(file_path: str) -> str:
    """
    Extracts text from a PDF file using PyMuPDF (fitz) or pypdf.
    
    Handles:
    - Empty files
    - Corrupted PDFs
    - Scanned PDFs (contains images without selectable text) -> raises clear HTTPException
    """
    if not os.path.exists(file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Resume file not found at path: {file_path}"
        )

    file_size = os.path.getsize(file_path)
    if file_size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded PDF file is empty (0 bytes)."
        )

    # 1. Try PyMuPDF (fitz) if installed
    try:
        import fitz
        doc = fitz.open(file_path)
        pages_text = []
        for page in doc:
            t = page.get_text()
            if t:
                pages_text.append(t.strip())
        doc.close()
        full_text = "\n\n".join(pages_text).strip()
        if full_text:
            return full_text
    except ImportError:
        pass
    except Exception:
        pass

    # 2. Try pdfplumber if installed
    try:
        import pdfplumber
        with pdfplumber.open(file_path) as pdf:
            pages_text = []
            for page in pdf.pages:
                t = page.extract_text()
                if t:
                    pages_text.append(t.strip())
            full_text = "\n\n".join(pages_text).strip()
            if full_text:
                return full_text
    except ImportError:
        pass
    except Exception:
        pass

    # 3. Standard pypdf extraction (installed & tested)
    try:
        reader = PdfReader(file_path)
        if len(reader.pages) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="PDF has 0 pages."
            )

        extracted_chunks = []
        for idx, page in enumerate(reader.pages):
            page_text = page.extract_text()
            if page_text:
                extracted_chunks.append(page_text.strip())

        full_text = "\n\n".join(extracted_chunks).strip()

        # Scanned PDF detection
        if not full_text:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "Scanned PDF detected. The document contains images or flattened pages "
                    "without selectable text; OCR (Optical Character Recognition) is required to extract information."
                )
            )

        return full_text

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unable to read or parse PDF file. The file may be corrupted: {str(exc)}"
        )


def extract_text_from_docx(file_path: str) -> str:
    """
    Extracts text from a DOCX file using python-docx.
    Reads both paragraph blocks and tabular data.
    """
    if not os.path.exists(file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Resume file not found at path: {file_path}"
        )

    file_size = os.path.getsize(file_path)
    if file_size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded DOCX file is empty (0 bytes)."
        )

    try:
        import docx
        doc = docx.Document(file_path)
        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    paragraphs.append(row_text)

        full_text = "\n\n".join(paragraphs).strip()
        if not full_text:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The DOCX file appears to have no readable text."
            )
        return full_text
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unable to read or parse DOCX file. The file may be corrupted: {str(exc)}"
        )


def extract_text_from_resume(file_path: str, ext: str) -> str:
    """
    Unified text extraction dispatcher for PDF and DOCX files.
    """
    ext = ext.lower().strip()
    if ext == ".pdf":
        return extract_text_from_pdf(file_path)
    elif ext in [".docx", ".doc"]:
        return extract_text_from_docx(file_path)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format '{ext}'. Only .pdf and .docx files are accepted."
        )

