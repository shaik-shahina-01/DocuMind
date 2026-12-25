
import pymupdf
import pytesseract

from PIL import Image
from pathlib import Path
from io import BytesIO


# Tesseract installation location
pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)


def extract_text_from_image(image_path):
    """
    Extract text from JPG or PNG images.
    """

    image_path = Path(image_path)

    if not image_path.exists():
        raise FileNotFoundError(
            f"Image not found: {image_path}"
        )

    image = Image.open(image_path).convert("RGB")

    return pytesseract.image_to_string(
        image,
        lang="eng"
    ).strip()


def extract_pages_from_pdf(pdf_path):
    """
    Extract text page by page.
    Supports normal and scanned PDF pages.
    """

    pdf_path = Path(pdf_path)

    if not pdf_path.exists():
        raise FileNotFoundError(
            f"PDF not found: {pdf_path}"
        )

    document = pymupdf.open(pdf_path)

    pages = []

    try:

        for page_number, page in enumerate(
            document,
            start=1
        ):

            extracted_text = page.get_text("text").strip()

            if len(extracted_text) >= 20:

                print(
                    f"Page {page_number}: Normal extraction"
                )

            else:

                print(
                    f"Page {page_number}: Using OCR"
                )

                pix = page.get_pixmap(
                    matrix=pymupdf.Matrix(2, 2),
                    alpha=False
                )

                image = Image.open(
                    BytesIO(pix.tobytes("png"))
                ).convert("RGB")

                extracted_text = pytesseract.image_to_string(
                    image,
                    lang="eng"
                ).strip()

            pages.append({
                "page_number": page_number,
                "text": extracted_text
            })

    finally:
        document.close()

    return pages


def extract_pages_from_document(file_path):
    """
    Return document content as page records.
    """

    file_path = Path(file_path)

    extension = file_path.suffix.lower()

    if extension == ".pdf":

        return extract_pages_from_pdf(file_path)

    elif extension in [".png", ".jpg", ".jpeg"]:

        return [{
            "page_number": 1,
            "text": extract_text_from_image(file_path)
        }]

    else:

        raise ValueError(
            "Unsupported file format. "
            "Please upload PDF, PNG, JPG or JPEG."
        )


def extract_text_from_pdf(pdf_path):
    """
    Backward-compatible plain-text PDF extraction.
    """

    pages = extract_pages_from_pdf(pdf_path)

    return "\n".join(
        page["text"] for page in pages
    )


def extract_text_from_document(file_path):
    """
    Backward-compatible plain-text extraction.
    """

    pages = extract_pages_from_document(file_path)

    return "\n".join(
        page["text"] for page in pages
    )
