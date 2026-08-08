# Intelligent Resume Analyzer

A pure Python resume screening tool built with only the standard library.

## Features
- Reads job description text and resume text
- Supports .txt and .docx resume files
- Computes a keyword-based match score
- Shows the keywords that matched between the JD and resume
- Includes a simple Tkinter desktop interface

## Rules followed
- No external packages, libraries, or APIs
- No third-party resume parsing libraries
- All analysis logic implemented in pure Python using the standard library

## How to run

### Terminal version
```bash
python3 resume_analyzer.py
```

### Run tests
```bash
python3 -m unittest discover -s tests -v
```

## Notes
- PDF input is intentionally not supported in this version because it would require a third-party parser.
- The tool uses built-in text cleaning, tokenization, and keyword matching logic.
