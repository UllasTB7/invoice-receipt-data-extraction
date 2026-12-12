# Invoice & Receipt Data Extraction Application

A Python and Streamlit web application built with **Google Gemini (`google-genai`)**, **Pydantic**, **Pandas**, **PyMuPDF**, and **python-dotenv** to extract, validate, edit, evaluate, and export structured data from invoices and receipts.

---

## Features

1. **Multi-Format Upload**: Upload **PDF**, **JPG**, and **PNG** invoices or receipts (PDF pages are rendered to crisp PNG previews using **PyMuPDF**).
2. **Paste Raw Text**: Paste plain-text invoices or receipts directly into the extraction box.
3. **Structured Field Extraction**: Extracts `vendor_name`, `invoice_number`, `date`, `currency`, `line_items` (`description`, `quantity`, `unit_price`, `line_total`), `subtotal`, `tax`, and `total`.
4. **Structured JSON Generation**: Uses Gemini structured outputs (`response_schema`) and provides downloadable JSON.
5. **Pydantic Validation**: Enforces strict schema types and safe coercion via `models.py` and `validator.py`.
6. **Missing Fields & Date Format Checks**: Flags missing required fields and parses/normalizes common date formats to ISO `YYYY-MM-DD`.
7. **Totals & Math Mismatch Detection**: Checks `quantity * unit_price = line_total`, `sum(line_items) == subtotal`, and `subtotal + tax == total`, flagging any differences.
8. **Confidence Information**: Displays overall and per-field confidence scores along with model notes.
9. **Side-by-Side Comparison**: Displays the original PDF/image/text on the left beside extracted fields on the right.
10. **Interactive Editing**: Edit header fields and line items (`st.data_editor`) with live Pydantic and math re-validation.
11. **CSV & JSON Export**: Generates flattened line-item CSVs and summary CSVs with **Pandas**.
12. **15 Varied Sample Invoices**: Includes 15 realistic invoices/receipts across SaaS, retail, dining, medical, utilities, logistics, hospitality, automotive, pharmacy, international EUR/DD-MM-YYYY, and a flawed edge-case receipt (`sample_invoices.py`).
13. **Field-Level Accuracy Measurement**: Compares extracted fields against sample ground truth per field and across batch runs.

---

## Project Files

- `app.py` — Streamlit UI with side-by-side layout, editing, validation, accuracy benchmark, and CSV/JSON export.
- `invoice_extractor.py` — Gemini API (`google-genai`) client, PyMuPDF (`fitz`) PDF rendering/text extraction, and error handling.
- `models.py` — Pydantic v2 data models for extracted invoices, confidence scores, validation reports, and accuracy metrics.
- `validator.py` — Missing field checks, date format validation, math mismatch verification, Pandas DataFrame builders, and accuracy measurement.
- `sample_invoices.py` — 15 varied sample invoices with ground-truth labels.
- `requirements.txt` — Python dependencies.
- `.env.example` — Environment variable template (`GEMINI_API_KEY`).
- `.gitignore` — Excludes `.env`, virtual environments, `__pycache__`, and macOS `.DS_Store`.

---

## How to Run on macOS Using Terminal

### 1. Open Terminal and navigate to the project folder
```bash
cd /path/to/your/project
```

### 2. Verify Python 3 is installed (Python 3.10+ recommended)
```bash
python3 --version
```

### 3. Create and activate a virtual environment
```bash
python3 -m venv .venv
source .venv/bin/activate
```
*(Your terminal prompt should now show `(.venv)`.)*

### 4. Install required Python packages
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 5. Configure your Gemini API Key securely
Create a `.env` file from `.env.example`:
```bash
cp .env.example .env
```
Open `.env` in your editor (or via `nano .env`) and replace the placeholder with your real API key from [Google AI Studio](https://aistudio.google.com/):
```env
GEMINI_API_KEY="your_actual_api_key_here"
GEMINI_MODEL="gemini-3.5-flash-lite"
```
> **Security Note:** Never commit `.env` to Git or hardcode your API key in Python files. `.gitignore` already ignores `.env`.

### 6. Start the Streamlit app
```bash
streamlit run app.py
```
Streamlit will automatically open the application in your default browser (usually at `http://localhost:8501`).

### 7. Stop the app when finished
Press `Ctrl + C` in Terminal, and run `deactivate` if you want to exit the virtual environment.
