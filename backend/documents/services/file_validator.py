
from pathlib import Path
from zipfile import ZipFile, BadZipFile


MAX_DOCX_UNCOMPRESSED_SIZE = 100 * 1024 * 1024


def validate_file_content(uploaded_file):

    extension = Path(
        uploaded_file.name
    ).suffix.lower()

    try:

        if uploaded_file.size == 0:
            raise ValueError("The uploaded file is empty.")

        uploaded_file.seek(0)

        # PDF validation
        if extension == ".pdf":

            header = uploaded_file.read(1024)

            if not header.startswith(b"%PDF-"):

                raise ValueError(
                    "Invalid PDF file content."
                )

        # DOCX validation
        elif extension == ".docx":

            try:

                with ZipFile(uploaded_file) as archive:

                    names = set(archive.namelist())

                    required_files = {
                        "[Content_Types].xml",
                        "word/document.xml"
                    }

                    if not required_files.issubset(names):

                        raise ValueError(
                            "Invalid DOCX file content."
                        )

                    total_size = sum(
                        item.file_size
                        for item in archive.infolist()
                    )

                    if total_size > MAX_DOCX_UNCOMPRESSED_SIZE:

                        raise ValueError(
                            "The DOCX file is too large "
                            "after decompression."
                        )

            except BadZipFile:

                raise ValueError(
                    "Invalid DOCX file content."
                )

        # TXT and CSV validation
        elif extension in {".txt", ".csv"}:

            content = uploaded_file.read()

            try:

                text = content.decode("utf-8-sig")

            except UnicodeDecodeError:

                text = content.decode("latin-1")

            if not text.strip():

                raise ValueError(
                    "The file contains no readable text."
                )

            if any(
                ord(character) < 32
                and character not in "\n\r\t"
                or 127 <= ord(character) <= 159
                for character in text
            ):

                raise ValueError(
                    "Binary content is not allowed "
                    "in text files."
                )

        else:

            raise ValueError(
                "Unsupported document format."
            )

        return True

    finally:

        # Reset the file pointer before saving.
        uploaded_file.seek(0)
