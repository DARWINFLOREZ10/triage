from io import BytesIO
from pathlib import PurePath
from zipfile import BadZipFile, ZipFile

from docx import Document as WordDocument
from pypdf import PdfReader

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}
MAX_PAGES = 200
MAX_CHARACTERS = 500_000
MAX_UNZIPPED_BYTES = 50 * 1024 * 1024


class UnreadableDocument(Exception):
    pass


def extension_of(filename: str) -> str:
    return PurePath(filename).suffix.lower()


def extract_text(filename: str, data: bytes) -> str:
    extractors = {".pdf": _from_pdf, ".docx": _from_docx, ".txt": _from_text, ".md": _from_text}
    extractor = extractors.get(extension_of(filename))
    if extractor is None:
        raise UnreadableDocument("Formato no admitido")

    try:
        text = extractor(data).strip()
    except UnreadableDocument:
        raise
    except Exception as error:
        # Las librerías lanzan errores muy variados ante archivos dañados.
        raise UnreadableDocument("El archivo está dañado o no se puede leer") from error

    if not text:
        raise UnreadableDocument("El archivo no contiene texto")
    if len(text) > MAX_CHARACTERS:
        raise UnreadableDocument("El documento es demasiado largo")
    return text


def _from_pdf(data: bytes) -> str:
    reader = PdfReader(BytesIO(data))
    if len(reader.pages) > MAX_PAGES:
        raise UnreadableDocument(f"El PDF supera las {MAX_PAGES} páginas")
    return "\n\n".join(page.extract_text() or "" for page in reader.pages)


def _from_docx(data: bytes) -> str:
    try:
        with ZipFile(BytesIO(data)) as archive:
            if sum(item.file_size for item in archive.infolist()) > MAX_UNZIPPED_BYTES:
                raise UnreadableDocument("El documento es demasiado grande al descomprimir")
    except BadZipFile as error:
        raise UnreadableDocument("El archivo no es un documento de Word válido") from error
    return "\n\n".join(paragraph.text for paragraph in WordDocument(BytesIO(data)).paragraphs)


def _from_text(data: bytes) -> str:
    if b"\x00" in data:
        raise UnreadableDocument("El archivo no es de texto")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise UnreadableDocument("El texto debe estar en UTF-8") from error
