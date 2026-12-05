
from pathlib import Path

import pymupdf
import pandas as pd

from docx import Document as WordDocument


SUPPORTED_FORMATS = {".pdf", ".docx", ".txt", ".csv"}


def extract_document(file_path):

    path = Path(file_path)
    extension = path.suffix.lower()

    if extension not in SUPPORTED_FORMATS:
        raise ValueError(
            f"Unsupported file format: {extension}"
        )

    extracted_pages = []

    # PDF extraction
    if extension == ".pdf":

        with pymupdf.open(str(path)) as pdf:

            for page_number, page in enumerate(pdf, start=1):

                text = page.get_text("text").strip()

                if text:
                    extracted_pages.append({
                        "text": text,
                        "page_number": page_number
                    })

    # DOCX extraction
    elif extension == ".docx":

        document = WordDocument(str(path))

        paragraphs = [
            paragraph.text.strip()
            for paragraph in document.paragraphs
            if paragraph.text.strip()
        ]

        if paragraphs:
            extracted_pages.append({
                "text": "\n".join(paragraphs),
                "page_number": None
            })

        # Extract table contents too
        for table in document.tables:

            for row in table.rows:

                row_text = " | ".join(
                    cell.text.strip()
                    for cell in row.cells
                )

                if row_text.strip():
                    extracted_pages.append({
                        "text": row_text,
                        "page_number": None
                    })

    # TXT extraction
    elif extension == ".txt":

        try:
            text = path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            text = path.read_text(encoding="latin-1")

        if text.strip():
            extracted_pages.append({
                "text": text,
                "page_number": None
            })

    # CSV extraction
    elif extension == ".csv":

        dataframe = pd.read_csv(path)

        if dataframe.empty:
            raise ValueError("CSV file contains no data rows.")

        for index, row in dataframe.iterrows():

            row_text = " | ".join(
                f"{column}: {value}"
                for column, value in row.items()
                if pd.notna(value)
            )

            if row_text.strip():
                extracted_pages.append({
                    "text": row_text,
                    "page_number": int(index) + 1
                })

    if not extracted_pages:
        raise ValueError(
            "No readable text was extracted from this document."
        )

    return extracted_pages
