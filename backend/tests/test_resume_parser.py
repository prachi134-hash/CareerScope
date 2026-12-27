
from io import BytesIO
import pytest
from app.services.resume_parser import extract_text, ResumeError


def test_rejects_invalid_pdf():
    with pytest.raises(ResumeError):
        extract_text(BytesIO(b"This is not a PDF"))


def test_rejects_empty_pdf():
    from reportlab.pdfgen import canvas

    stream = BytesIO()
    pdf = canvas.Canvas(stream)
    pdf.showPage()
    pdf.save()
    stream.seek(0)

    with pytest.raises(ResumeError):
        extract_text(stream)
