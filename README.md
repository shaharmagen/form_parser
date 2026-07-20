# Part 1 — Form Parser (Bituach Leumi Field Extraction)
 
Extracts structured JSON from National Insurance Institute work-injury forms
(PDF/JPG, Hebrew/English) using Azure Document Intelligence for OCR
and Azure OpenAI (GPT-4o) for field extraction, with a Streamlit UI.
 
## Setup
 
```bash
cd part1_form_parser
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
 
cp .env.example .env
# then edit .env with the Azure credentials from your assignment email
```
 
## Run the app
 
```bash
streamlit run app.py
```
 
Open the local URL Streamlit prints, upload a form, and click **Extract fields**.
 