# Minimal Requirements for OCR Search Tool

## Core Dependencies Only

If you only need the basic search functionality without PDF/image processing:

```bash
pip install requests python-dotenv
```

## Configuration

1. Copy `.env.example` to `.env`
2. Add your OpenRouter API key:
   ```
   OPENROUTER_API_KEY=your_api_key_here
   ```

## Run

```bash
python app.py
```

## Optional Dependencies

Only install these if you plan to process PDFs or images:

```bash
pip install pdf2image pytesseract pillow pikepdf pymupdf pydub
```

For OCR functionality, you'll also need:
- Tesseract OCR installed on your system
- Poppler for PDF processing
