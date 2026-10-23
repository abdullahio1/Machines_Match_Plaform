from pypdf import PdfReader


def read_cv(pdf) -> str:
    # A path (CLI) or a binary file object (Streamlit upload)
    reader = PdfReader(pdf)

    text = ""

    for page in reader.pages:
        page_text = page.extract_text()

        if page_text:
            text += page_text + "\n"
    return text.strip()
