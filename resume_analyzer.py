import argparse
import re
import zlib
import zipfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET


STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "for", "from", "has", "have",
    "in", "is", "it", "its", "of", "on", "or", "our", "that", "the", "their", "this", "to",
    "was", "were", "with", "will", "you", "your", "can", "could", "do", "does", "doing", "if",
    "into", "not", "so", "than", "then", "there", "they", "we", "who", "which", "while", "why",
    "years", "year", "experience", "experienced", "skills", "skill", "strong", "good", "teamwork",
    "communication", "develop", "developed", "work", "working", "life", "world",
    "need"
}

TECHNICAL_SKILLS = {
    "python", "sql", "aws", "java", "javascript", "typescript", "react", "node", "docker",
    "kubernetes", "git", "linux", "html", "css", "rest", "api", "mysql", "postgresql",
    "mongodb", "spark", "hadoop", "ai", "ml", "data", "azure", "gcp", "google", "cloud"
}


def normalize_text(text):
    if not text:
        return ""
    text = text.lower()
    text = text.replace("\n", " ")
    text = text.replace("\t", " ")
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def stem_word(word):
    if len(word) <= 4:
        return word
    if word in {"engineer", "engineers", "engineered", "engineering"}:
        return "engineer"
    if word in {"developer", "developers"}:
        return "developer"
    if word.endswith("ing") and len(word) > 5:
        return word[:-3]
    if word.endswith("ed") and len(word) > 4 and word != "developed":
        return word[:-2]
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    if word.endswith("s") and len(word) > 3:
        return word[:-1]
    if word.endswith("er") and len(word) > 4:
        return word[:-2]
    return word


def clean_token(token):
    if not token:
        return None
    token = token.strip().lower()
    if len(token) <= 1:
        return None
    if re.fullmatch(r"\d+", token):
        return None
    if re.fullmatch(r"[a-f0-9]{6,}", token):
        return None
    if re.fullmatch(r"(?:\d[\d\-+().]{6,}\d)", token):
        return None
    if "@" in token or ".com" in token or ".org" in token:
        return None
    if token in STOPWORDS:
        return None
    if re.fullmatch(r"[a-z]+", token) is None:
        return None
    token = stem_word(token)
    return token


def tokenize(text):
    cleaned = normalize_text(text)
    if not cleaned:
        return []
    tokens = []
    for raw_token in cleaned.split():
        token = clean_token(raw_token)
        if token:
            tokens.append(token)
    return tokens


def decode_pdf_literal(text):
    result = []
    i = 0
    while i < len(text):
        char = text[i]
        if char == "\\" and i + 1 < len(text):
            nxt = text[i + 1]
            escape_map = {"n": "\n", "r": "\r", "t": "\t", "b": "\b", "f": "\f", "(": "(", ")": ")", "\\": "\\"}
            if nxt in escape_map:
                result.append(escape_map[nxt])
                i += 2
                continue
            if nxt.isdigit():
                octal = []
                j = i + 1
                while j < len(text) and len(octal) < 3 and text[j].isdigit():
                    octal.append(text[j])
                    j += 1
                if octal:
                    try:
                        result.append(chr(int("".join(octal), 8)))
                    except ValueError:
                        result.append("\\")
                        result.append(nxt)
                        i = i + 1
                        continue
                    i = j
                    continue
            result.append(nxt)
            i += 2
            continue
        result.append(char)
        i += 1
    return "".join(result)


def read_text_from_file(path):
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    suffix = path.suffix.lower()
    if suffix == ".txt":
        return path.read_text(encoding="utf-8", errors="ignore")

    if suffix == ".docx":
        with zipfile.ZipFile(path) as archive:
            xml_data = archive.read("word/document.xml")
        root = ET.fromstring(xml_data)
        ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        texts = []
        for elem in root.findall(".//w:t", ns):
            if elem.text:
                texts.append(elem.text)
        return " ".join(texts)

    if suffix == ".pdf":
        raw_bytes = path.read_bytes()
        text_chunks = []
        stream_pattern = re.compile(rb"stream\r?\n(.*?)\r?\nendstream", re.S)
        for stream_data in stream_pattern.findall(raw_bytes):
            try:
                decoded = zlib.decompress(stream_data)
            except Exception:
                decoded = stream_data
            text = decoded.decode("latin-1", errors="ignore")
            text_chunks.append(text)

        if not text_chunks:
            text_chunks.append(raw_bytes.decode("latin-1", errors="ignore"))

        combined_text = " ".join(text_chunks)
        literals = []
        for match in re.finditer(r"\((.*?)\)", combined_text, re.S):
            literals.append(decode_pdf_literal(match.group(1)))

        if literals:
            return " ".join(literal for literal in literals if literal.strip())

        return re.sub(r"[^\x20-\x7e]", " ", combined_text)

    raise ValueError("Unsupported file format. Use .txt or .docx only.")


def extract_keywords(text):
    tokens = tokenize(text)
    counts = Counter(tokens)
    return counts


def score_match(jd_text, resume_text):
    jd_tokens = set(tokenize(jd_text))
    resume_tokens = set(tokenize(resume_text))

    if not jd_tokens:
        return 0.0, []

    common_tokens = sorted(jd_tokens & resume_tokens)
    if not common_tokens:
        return 0.0, []

    overlap = len(common_tokens) / len(jd_tokens)
    return round(overlap, 4), common_tokens


def analyze_resume(jd_text, resume_text):
    jd_tokens = tokenize(jd_text)
    resume_tokens = tokenize(resume_text)

    jd_counter = Counter(jd_tokens)
    resume_counter = Counter(resume_tokens)

    jd_keywords = sorted(set(jd_counter.keys()))

    if not jd_keywords:
        return {
            "score": 0.0,
            "matched_keywords": [],
            "missing_keywords": [],
            "jd_keywords": [],
            "resume_keywords": [],
        }

    matched_keywords = [keyword for keyword in jd_keywords if resume_counter.get(keyword, 0) > 0]
    missing_keywords = [keyword for keyword in jd_keywords if keyword not in matched_keywords]

    technical_matches = sum(1 for keyword in matched_keywords if keyword in TECHNICAL_SKILLS)
    technical_total = sum(1 for keyword in jd_keywords if keyword in TECHNICAL_SKILLS)

    if technical_total:
        technical_score = technical_matches / technical_total
    else:
        technical_score = 0.0

    base_score = round(len(matched_keywords) / len(jd_keywords), 4)
    score = round((base_score * 0.7) + (technical_score * 0.3), 4)

    return {
        "score": score,
        "matched_keywords": sorted(set(matched_keywords)),
        "missing_keywords": sorted(set(missing_keywords)),
        "jd_keywords": jd_keywords,
        "resume_keywords": sorted(set(resume_counter.keys())),
    }


def format_result(result):
    matched = ", ".join(result["matched_keywords"]) if result["matched_keywords"] else "None"
    missing = ", ".join(result["missing_keywords"]) if result["missing_keywords"] else "None"
    percentage = f"{result['score'] * 100:.0f}%"
    return (
        f"Match Score: {percentage}\n"
        f"Matched Keywords: {matched}\n"
        f"Missing Keywords: {missing}"
    )


def main():
    parser = argparse.ArgumentParser(description="Analyze a resume against a job description")
    parser.add_argument("jd_file", nargs="?", help="Path to the job description text file")
    parser.add_argument("resume_file", nargs="?", help="Path to the resume file (.txt, .docx, or .pdf)")
    args = parser.parse_args()

    if not args.jd_file or not args.resume_file:
        print("Usage: python3 resume_analyzer.py <job_description_file> <resume_file>")
        return

    jd_text = Path(args.jd_file).read_text(encoding="utf-8", errors="ignore")
    resume_text = read_text_from_file(args.resume_file)
    result = analyze_resume(jd_text, resume_text)
    print(format_result(result))


if __name__ == "__main__":
    main()
