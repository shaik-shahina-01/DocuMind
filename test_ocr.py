
from backend.ocr_processor import extract_text_from_document
from pathlib import Path
import sys


# Use the supplied path or default to sample.pdf
if len(sys.argv) > 1:

    file_path = Path(sys.argv[1])

else:

    file_path = Path("data/sample.pdf")


print("\n========== DOCUMIND OCR TEST ==========")

print("Processing:", file_path)

try:

    extracted_text = extract_text_from_document(file_path)

    print("\n========== EXTRACTED TEXT ==========\n")

    print(extracted_text)

    print("\n========== PROCESSING SUMMARY ==========")

    print("File:", file_path.name)

    print("Characters extracted:", len(extracted_text))

    if extracted_text.strip():

        print("Status: Text extraction successful")

    else:

        print("Status: No text detected")

except Exception as error:

    print("\nERROR:", error)
