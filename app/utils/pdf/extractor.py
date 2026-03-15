import io
import json
import os
import re
from typing import List

import PyPDF2
import requests
from langchain.docstore.document import Document
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import TextLoader


def str_to_doc(text: str, name: str):
    folder_name = "docs"
    if not os.path.exists(folder_name):
        os.makedirs(folder_name)
    file_name = name + ".txt"
    path = os.path.join(folder_name, file_name)
    with open(path, "w", encoding="utf-8") as file:
        file.write(text)
    loader = TextLoader(path)
    return loader.load()


def extract_text(url: str) -> List[Document]:
    """
    Extracts data from the given PDF URL, splits the text into chunks,
    and returns a list of Document chunks.
    """
    response = requests.get(url)
    pdf_content = io.BytesIO(response.content)
    pdf_reader = PyPDF2.PdfReader(pdf_content)
    text = ""
    for page_number in range(len(pdf_reader.pages)):
        text += pdf_reader.pages[page_number].extract_text()

    text = text.encode("ascii", "backslashreplace").decode("ascii", "ignore")
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=300,
    )
    chunks = text_splitter.split_text(text)
    docs: List[Document] = []
    for chunk in chunks:
        docs.append(Document(page_content=chunk))

    return docs


def extract_text_from_bytes(pdf_bytes: bytes) -> List[Document]:
    """
    Extracts data from a PDF provided as raw bytes, splits the text into chunks,
    and returns a list of Document chunks.
    """
    pdf_content = io.BytesIO(pdf_bytes)
    pdf_reader = PyPDF2.PdfReader(pdf_content)
    text = ""
    for page_number in range(len(pdf_reader.pages)):
        text += pdf_reader.pages[page_number].extract_text()

    text = text.encode("ascii", "backslashreplace").decode("ascii", "ignore")
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=300,
    )
    chunks = text_splitter.split_text(text)
    docs: List[Document] = []
    for chunk in chunks:
        docs.append(Document(page_content=chunk))

    return docs


def extract_headings_from_pdf(pdf_path: str) -> List[str]:
    headings: List[str] = []
    with open(pdf_path, "rb") as file:
        reader = PyPDF2.PdfReader(file)
        for page_num in range(len(reader.pages)):
            page = reader.pages[page_num]
            text = page.extract_text() or ""
            pattern = r"([^\n]+(?:\n[^\n]+)*)\nProfile Applicability"
            matches = re.findall(pattern, text)
            for match in matches:
                heading = " ".join(line.strip() for line in match.split("\n"))
                headings.append(heading)
    return headings


def save_headings_to_json(headings: List[str], output_path: str) -> None:
    output_data = {"headings": headings}
    with open(output_path, "w") as json_file:
        json.dump(output_data, json_file, indent=4)


__all__ = [
    "str_to_doc",
    "extract_text",
    "extract_text_from_bytes",
    "extract_headings_from_pdf",
    "save_headings_to_json",
]

