
from backend.ocr_processor import extract_pages_from_document

pages = extract_pages_from_document("data/sample.pdf")

for page in pages:
    if page["page_number"] == 3:
        print("\n========== PAGE 3 RAW TEXT ==========\n")
        print(repr(page["text"]))

        print("\n========== PAGE 3 LINE BY LINE ==========\n")

        for line in page["text"].splitlines():
            print(repr(line))
