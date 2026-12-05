import pymupdf
import requests
import json

from pathlib import Path
from bs4 import BeautifulSoup

def extract_documents(documents_dir, websites_file, output_file):
    documents = []

    # Extract PDF documents
    for pdf_file in Path(documents_dir).glob("*.pdf"):

        print(f"PDF file is {pdf_file}")

        with pymupdf.open(pdf_file) as pdf:

            for page_number, page in enumerate(pdf, start=1):

                width = page.rect.width
                height = page.rect.height

                # Define left column region
                left_rect = pymupdf.Rect(
                    0, 0, width / 2, height - 60
                )

                # Define right column region
                right_rect = pymupdf.Rect(
                    width / 2, 0, width, height - 60
                )

                # Extract left column
                left_text = page.get_text(
                    clip=left_rect,
                    sort=True
                ).strip()

                # Extract right column
                right_text = page.get_text(
                    clip=right_rect,
                    sort=True
                ).strip()

                # Combine both columns in correct order
                text = left_text + "\n" + right_text
                text = text.strip()

                print(f"Extracted text is {text}")

                if text:
                    documents.append({
                        "source_type": "pdf",
                        "source": pdf_file.name,
                        "page": page_number,
                        "text": text
                    })

    # Extract website content
    with open(websites_file, encoding="utf-8") as file:

        urls = file.read().splitlines()

    for url in urls:

        if not url.strip():
            continue

        response = requests.get(url.strip(), timeout=30)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        for tag in soup(["script", "style", "nav",
                         "footer", "header", "aside"]):
            tag.decompose()

        content = soup.find("main") or soup.find("article") or soup

        text = content.get_text(separator="\n", strip=True)

        if text:
            documents.append({
                "source_type": "website",
                "source": url.strip(),
                "page": None,
                "text": text
            })

    # Save extracted documents
    with open(output_file, "w", encoding="utf-8") as file:

        json.dump(documents, file, indent=2, ensure_ascii=False)

    print("Extracted document sections:", len(documents))
    return documents
