"""
Central config — file paths, domain mapping, model names.
Edit DOCUMENT_MAP to point at wherever you actually saved the
NyayaSetu_documents.zip contents on your machine.
"""
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
PROCESSED_DIR = os.path.join(BASE_DIR, "data", "processed")
MODELS_DIR = os.path.join(BASE_DIR, "models")

os.makedirs(RAW_DIR, exist_ok=True)
os.makedirs(PROCESSED_DIR, exist_ok=True)
os.makedirs(MODELS_DIR, exist_ok=True)

# ---- Our internal domain names (what the classifier predicts) ----
DOMAINS = ["tenant", "consumer", "harassment", "rti"]

# ---- Map OUR domain names -> the website's existing domain names ----
# The website (legal_helper) was built against an older 4-domain set.
# Confirm/adjust this mapping with your teammate before final integration.
DOMAIN_MAP_TO_WEBSITE = {
    "tenant": "tenant",
    "consumer": "consumer",
    "harassment": "harassment",
    "rti": "rti",
}

# ---- Map OUR complexity labels -> the website's expected labels ----
# Confirmed by inspecting frontend/src/utils/constants.js — the
# ComplexityBadge component styles ONLY these exact capitalized strings.
# Anything else renders as an unstyled gray badge.
COMPLEXITY_MAP_TO_WEBSITE = {
    "simple": "Low",
    "medium": "Medium",
    "complex": "High",
}

# ---- Every source document -> (filepath, our domain, human-readable source name) ----
# Fill in the actual filenames from NyayaSetu_documents.zip once extracted into data/raw/
DOCUMENT_MAP = [
    # Review 1 target domains: primary legal sources used by the website.
    # The consumer filename intentionally includes the space present on disk.
    ("Maharashtra_Rent_Control_Act_1999.pdf", "tenant", "Maharashtra Rent Control Act 1999"),
    ("Consumer_Protection_Act_2019 .pdf", "consumer", "Consumer Protection Act 2019"),
    ("POSH_Act_2013.pdf", "harassment", "POSH Act 2013"),

    # Society law
    ("The_Societies_Registration_Act_1860.PDF", "society_law", "Societies Registration Act 1860"),
    ("MCS Bare Act and Rules.pdf", "society_law", "Maharashtra Co-operative Societies Act & Rules"),
    ("The_Maharashtra_Public_Trusts_Act_1950.PDF", "society_law", "Maharashtra Public Trusts Act 1950"),
    ("Societies Registration Checklist - English.pdf", "society_law", "Societies Registration Checklist"),
    ("Society information chart DPIIT 07-06-2024.pdf", "society_law", "Society Registration Info Chart (DPIIT)"),
    ("Deputy_Registrar_Complaint_Template.docx", "society_law", "Deputy Registrar Complaint Template"),

    # Criminal law
    ("a202345.pdf", "criminal_law", "Bharatiya Nyaya Sanhita 2023 (BNS)"),
    ("250884_2_english_01042024.pdf", "criminal_law", "Bharatiya Nagarik Suraksha Sanhita 2023 (BNSS)"),
    ("The Bharatiya Sakshya Bill, 2023.pdf", "criminal_law", "Bharatiya Sakshya Adhiniyam 2023 (BSA)"),
    ("FIR_Form_IF1.pdf", "criminal_law", "FIR Form IF1"),

    # RTI
    ("RTI Act, 2005 (Amended)-English Version.pdf", "rti", "RTI Act 2005 (Amended)"),
    ("RTIRules_2012_English_0.pdf", "rti", "RTI Rules 2012"),
    ("um_citizen (1).pdf", "rti", "RTI Online Portal User Manual"),

    # General rights
    ("20250408420654188.pdf", "general_rights", "NALSA Regulations 2010 (Free Legal Aid)"),

    # Cross-cutting (used across all domains' filing-assistance flows)
    ("General_Affidavit_Template.pdf", "general", "General Affidavit Template"),
]

# ---- Model names ----
EMBEDDING_MODEL = "law-ai/InLegalBERT"
RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"
LLM_MODEL = "meta-llama/Llama-2-7b-chat-hf"
LLM_FALLBACK_MODEL = "mistralai/Mistral-7B-Instruct-v0.2"  # use if Llama 2 access is pending
NLI_MODEL = "roberta-large-mnli"
HI_EN_MODEL = "ai4bharat/indictrans2-indic-en-1B"
EN_HI_MODEL = "ai4bharat/indictrans2-en-indic-1B"

LANG_CODES = {"hi": "hin_Deva", "ur": "urd_Arab", "en": "eng_Latn"}

# Official links shown with citations. Add URLs here as new primary sources
# are vetted; an empty URL means the source must not be presented as official.
SOURCE_URLS = {
    "RTI Act 2005 (Amended)": "https://www.indiacode.nic.in/bitstream/123456789/2065/1/aa2005.pdf",
    "Maharashtra Rent Control Act 1999": "https://maharashtra.gov.in/Upload/PDF/THE_MAHARASHTRA_RENT_CONTROL_ACT.pdf",
    "Consumer Protection Act 2019": "https://www.indiacode.nic.in/bitstream/123456789/15256/1/eng201935.pdf",
    "POSH Act 2013": "https://www.indiacode.nic.in/bitstream/123456789/2104/1/A2013-14.pdf",
}

# ---- Hugging Face datasets to pull directly (no PDF needed) ----
HF_DATASETS = [
    ("GSMS-B/indian-legal-sections-bns-bnss-bsa-2023", "criminal_law", "criminal_law_sections.jsonl"),
    ("GSMS-B/Indian-Legal-QA-BNS-BNSS-BSA", "criminal_law", "criminal_law_qa.jsonl"),
    ("gopesh123/Indian_constitution", "general_rights", "general_rights.jsonl"),
    ("jatinmehra/RTI-CASE-DATASET", "rti", "rti_cases.jsonl"),
]
