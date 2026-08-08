import tempfile
import unittest
import zipfile
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from resume_analyzer import analyze_resume, decode_pdf_literal, read_text_from_file


class ResumeAnalyzerTests(unittest.TestCase):
    def test_analyze_resume_returns_high_score_for_matching_skills(self):
        jd_text = "Need a Python developer with SQL and AWS experience. Strong teamwork and communication skills."
        resume_text = "Experienced Python developer with SQL and AWS work. Great teamwork and communication."

        result = analyze_resume(jd_text, resume_text)

        self.assertGreaterEqual(result["score"], 0.6)
        self.assertIn("python", result["matched_keywords"])
        self.assertIn("sql", result["matched_keywords"])
        self.assertIn("aws", result["matched_keywords"])

    def test_analyze_resume_returns_zero_score_for_no_matches(self):
        jd_text = "Need a Python developer with SQL and AWS experience."
        resume_text = "Background in finance and sales with no technical skills."

        result = analyze_resume(jd_text, resume_text)

        self.assertEqual(result["score"], 0.0)
        self.assertEqual(result["matched_keywords"], [])

    def test_read_text_from_file_supports_docx(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            docx_path = Path(tmpdir) / "sample.docx"
            with zipfile.ZipFile(docx_path, "w") as zf:
                zf.writestr(
                    "word/document.xml",
                    "<?xml version='1.0' encoding='UTF-8' ?><w:document xmlns:w='http://schemas.openxmlformats.org/wordprocessingml/2006/main'><w:body><w:p><w:r><w:t>Hello from a DOCX resume</w:t></w:r></w:p></w:body></w:document>",
                )

            text = read_text_from_file(str(docx_path))

            self.assertIn("Hello from a DOCX resume", text)

    def test_read_text_from_file_supports_pdf(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            pdf_path = Path(tmpdir) / "sample.pdf"
            pdf_path.write_bytes(
                b"%PDF-1.4\n1 0 obj<< /Type /Catalog /Pages 2 0 R>>endobj\n2 0 obj<< /Type /Pages /Kids[3 0 R] /Count 1>>endobj\n3 0 obj<< /Type /Page /Parent 2 0 R /MediaBox[0 0 300 144] /Contents 4 0 R>>endobj\n4 0 obj<< /Length 44 >>stream\nBT /F1 12 Tf 72 720 Td (PDF resume text) Tj ET\nendstream\nendobj\nxref\n0 5\n0000000000 65535 f \n0000000010 00000 n \n0000000062 00000 n \n0000000119 00000 n \n0000000206 00000 n \ntrailer<< /Size 5 /Root 1 0 R>>\nstartxref\n0\n%%EOF"
            )

            text = read_text_from_file(str(pdf_path))

            self.assertIn("PDF resume text", text)

    def test_decode_pdf_literal_handles_invalid_octal(self):
        result = decode_pdf_literal(r"resume \2 text")
        self.assertEqual(result, "resume \x02 text")

    def test_analyze_resume_normalizes_variants_and_filters_noise(self):
        jd_text = "Need engineer and Python and SQL skills"
        resume_text = "Experienced engineers, engineered systems, Python, SQL. Phone: 9361411047 email: test@example.com"

        result = analyze_resume(jd_text, resume_text)

        self.assertEqual(result["score"], 1.0)
        self.assertIn("engineer", result["matched_keywords"])
        self.assertIn("python", result["matched_keywords"])
        self.assertIn("sql", result["matched_keywords"])
        self.assertEqual(result["missing_keywords"], [])

    def test_analyze_resume_reports_missing_keywords(self):
        jd_text = "Need Python backend developer"
        resume_text = "Python developer with strong leadership skills and life experience"

        result = analyze_resume(jd_text, resume_text)

        self.assertEqual(result["score"], 0.7667)
        self.assertIn("python", result["matched_keywords"])
        self.assertIn("developer", result["matched_keywords"])
        self.assertIn("backend", result["missing_keywords"])


if __name__ == "__main__":
    unittest.main()
