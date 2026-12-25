
import re


def split_into_sentences(text):
    """Split text into sentences while preserving useful content."""
    if not text:
        return []

    text = re.sub(r"\s+", " ", text).strip()

    if not text:
        return []

    return [
        sentence.strip()
        for sentence in re.split(r"(?<=[.!?])\s+", text)
        if sentence.strip()
    ]


def detect_section(text):
    """
    Detect a numbered section heading in a line.
    Returns the section label or General.
    """
    if not text:
        return "General"

    line = text.strip()

    match = re.match(
        r"^(\d+(?:\.\d+)*\.?)\s+(.{2,100}?)\s*:?\s*$",
        line
    )

    if match and not re.search(r"[.!?]", match.group(2)):
        return f"{match.group(1)} {match.group(2).strip()}"

    return "General"



def _detect_heading(line):
    line = line.strip()

    if not line:
        return None

    # Descriptive numbered heading with body text on the same line.
    inline_match = re.match(
        r"^(\d+(?:\.\d+)+)\s+([^:]{2,100}?):\s*(.*)$",
        line
    )

    if inline_match:
        number = inline_match.group(1)
        heading = inline_match.group(2).strip()
        remaining_text = inline_match.group(3).strip()

        if len(heading.split()) <= 12 and not re.search(
            r"[.!?]", heading
        ):
            return f"{number} {heading}", remaining_text

    # A numbered clause without a descriptive heading.
    # Example: 4.5 In any event, failure to maintain...
    clause_match = re.match(
        r"^(\d+(?:\.\d+)+)\s+(.+)$",
        line
    )

    if clause_match:
        number = clause_match.group(1)
        body = clause_match.group(2).strip()
        return number, body

    # A standalone major heading, such as 1. Definitions.
    standalone_heading = detect_section(line)

    if standalone_heading != "General":
        return standalone_heading, ""

    return None



def _make_chunks(text, chunk_size=500, overlap=50):
    """Create sentence-aware chunks using character limits."""
    sentences = split_into_sentences(text)

    chunks = []
    current_chunk = ""

    for sentence in sentences:

        # Split unusually long sentences into smaller pieces.
        if len(sentence) > chunk_size:
            if current_chunk:
                chunks.append(current_chunk.strip())
                current_chunk = ""

            start = 0

            while start < len(sentence):
                end = start + chunk_size
                piece = sentence[start:end].strip()

                if piece:
                    chunks.append(piece)

                start += max(1, chunk_size - overlap)

            continue

        proposed = (
            f"{current_chunk} {sentence}".strip()
            if current_chunk
            else sentence
        )

        if len(proposed) <= chunk_size:
            current_chunk = proposed
        else:
            if current_chunk:
                chunks.append(current_chunk.strip())

            previous_overlap = current_chunk[-overlap:] if overlap else ""
            current_chunk = f"{previous_overlap} {sentence}".strip()

    if current_chunk:
        chunks.append(current_chunk.strip())

    return chunks


def chunk_text(text, chunk_size=500, overlap=50):
    """Backward-compatible text chunking function."""
    return _make_chunks(text, chunk_size, overlap)




def chunk_pages(pages, chunk_size=500, overlap=50):
    all_chunks = []
    current_section = "General"
    chunk_index = 0

    def parse_inline_heading(line):
        """Separate a numbered heading from its paragraph text."""

        match = re.match(
            r"^(\d+(?:\.\d+)+)\s+([^:]{2,100}?):\s*(.*)$",
            line.strip()
        )

        if not match:
            return None

        number, heading, body = match.groups()

        if len(heading.split()) > 12:
            return None

        return f"{number} {heading.strip()}", body.strip()

    for page in pages:
        page_number = page.get("page_number", 1)
        page_text = page.get("text", "")

        if not page_text.strip():
            continue

        lines = [
            line.strip()
            for line in page_text.splitlines()
            if line.strip()
        ]

        section_text = []

        def flush_section_text():
            nonlocal chunk_index

            if not section_text:
                return

            combined_text = " ".join(section_text).strip()

            if combined_text:
                text_chunks = _make_chunks(
                    combined_text,
                    chunk_size,
                    overlap
                )

                for text_chunk in text_chunks:
                    all_chunks.append({
                        "chunk_index": chunk_index,
                        "page_number": page_number,
                        "section": current_section,
                        "text": text_chunk
                    })

                    chunk_index += 1

            section_text.clear()

        i = 0

        while i < len(lines):
            line = lines[i]

            # Case 1: Number and heading are on separate lines.
            number_match = re.fullmatch(
                r"(\d+(?:\.\d+)*\.?)",
                line
            )

            if number_match:
                number = number_match.group(1)

                next_line = (
                    lines[i + 1]
                    if i + 1 < len(lines)
                    else ""
                )

                # Heading and body share the next line.
                if ":" in next_line:
                    heading, body = next_line.split(":", 1)

                    if (
                        len(heading.strip()) <= 100
                        and len(heading.split()) <= 8
                    ):
                        flush_section_text()

                        current_section = (
                            f"{number} {heading.strip()}"
                        )

                        if body.strip():
                            section_text.append(body.strip())

                        i += 2
                        continue

                # Major section heading, e.g. 4. followed by its title.
                if number.endswith(".") and "." not in number[:-1]:
                    flush_section_text()

                    current_section = f"{number} {next_line}".strip()

                    i += 2 if next_line else 1
                    continue

                # Numbered clause without a separate descriptive title.
                flush_section_text()
                current_section = number

                i += 1
                continue

            # Case 2: Number, heading and body share one line.
            inline_heading = parse_inline_heading(line)

            if inline_heading:
                flush_section_text()

                current_section, body = inline_heading

                if body:
                    section_text.append(body)

                i += 1
                continue

            # Ordinary paragraph.
            section_text.append(line)
            i += 1

        # Finish the page without resetting the current section.
        flush_section_text()

    return all_chunks
