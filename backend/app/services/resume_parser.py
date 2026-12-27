import re

import pdfplumber

MAX_PAGES = 6
MIN_CHARS = 200


class ResumeError(Exception):
    """Raised when the PDF can't be turned into usable text."""


def extract_text(stream):
    try:
        parts, uris = [], []

        with pdfplumber.open(stream) as pdf:
            for page in pdf.pages[:MAX_PAGES]:
                parts.append(page.extract_text() or "")

                try:
                    uris += [h["uri"] for h in page.hyperlinks if h.get("uri")]
                except Exception:
                    pass

        text = re.sub(r"[ \t]+", " ", "\n".join(parts)).strip()

        if len(text) < MIN_CHARS:
            raise ResumeError(
                "Could not read enough text from this PDF. "
                "If it is a scanned image, export a text-based PDF instead."
            )

        if uris:
            text += "\n" + " ".join(sorted(set(uris)))

        return text

    except ResumeError:
        raise
    except Exception as e:
        raise ResumeError("Could not read this PDF.") from e