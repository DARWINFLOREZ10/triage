from io import BytesIO

import pytest
from docx import Document as WordDocument
from pypdf import PdfWriter

from app.retrieval.chunking import split_text
from app.retrieval.extraction import UnreadableDocument, extract_text


def test_short_text_is_a_single_chunk():
    assert split_text("Reiniciar el servicio.") == ["Reiniciar el servicio."]


def test_long_text_is_split_with_overlap():
    words = " ".join(f"palabra{number}" for number in range(500))

    chunks = split_text(words, size=200, overlap=50)

    assert all(len(chunk) <= 200 for chunk in chunks)
    assert chunks[1].split()[0] in chunks[0].split()
    assert set(words.split()) == {word for chunk in chunks for word in chunk.split()}


def test_text_without_spaces_still_finishes():
    assert len(split_text("x" * 3000)) == 3


def test_word_documents_are_read():
    document = WordDocument()
    document.add_paragraph("Revisar la cola")
    buffer = BytesIO()
    document.save(buffer)

    assert extract_text("manual.docx", buffer.getvalue()) == "Revisar la cola"


def blank_pdf() -> bytes:
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    buffer = BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


@pytest.mark.parametrize(
    "filename, data",
    [
        ("vacio.pdf", blank_pdf()),
        ("roto.pdf", b"esto no es un pdf"),
        ("roto.docx", b"esto no es un docx"),
        ("binario.txt", b"abc\x00def"),
    ],
)
def test_unreadable_files_are_rejected(filename, data):
    with pytest.raises(UnreadableDocument):
        extract_text(filename, data)
