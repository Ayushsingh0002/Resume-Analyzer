"""Transient helper: generate tests/fixtures/sample.pdf via reportlab, then verify."""
import os
import sys

FIXTURE = os.path.join("tests", "fixtures", "sample.pdf")

os.makedirs(os.path.dirname(FIXTURE), exist_ok=True)

from reportlab.pdfgen import canvas

c = canvas.Canvas(FIXTURE)
c.drawString(72, 720, "Python SQL JavaScript Machine Learning Data Analysis")
c.showPage()
c.save()
print("WROTE", os.path.abspath(FIXTURE), os.path.getsize(FIXTURE), "bytes")
