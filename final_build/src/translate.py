"""
Step 8 - Hindi/Urdu <-> English translation wrapper (IndicTrans2).

GPU-friendly version: the two translation models stay in CPU memory and are moved to
the GPU only for the duration of one translation, then moved back and the GPU cache is
emptied. Reason: on an 8 GB GPU, keeping them resident next to Mistral made every later
language-model answer slow (100-200 s instead of 3-10 s) once a Hindi question had been asked.
Cost: about 1-2 s extra per Hindi/Urdu translation. English-only questions are unaffected.
"""
import re

import torch
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
try:
    from .config import HI_EN_MODEL, EN_HI_MODEL, LANG_CODES
except ImportError:
    from config import HI_EN_MODEL, EN_HI_MODEL, LANG_CODES

_indic_en_tok = _indic_en_model = None
_en_indic_tok = _en_indic_model = None
_ip = None
_translation_loaded = False


def load_translation_models():
    global _indic_en_tok, _indic_en_model, _en_indic_tok, _en_indic_model, _ip, _translation_loaded
    if _translation_loaded:
        return
    from IndicTransToolkit import IndicProcessor
    print("Loading translation models (first use, kept on CPU between requests)...")
    _indic_en_tok = AutoTokenizer.from_pretrained(HI_EN_MODEL, trust_remote_code=True)
    _indic_en_model = AutoModelForSeq2SeqLM.from_pretrained(
        HI_EN_MODEL, trust_remote_code=True, dtype=torch.float16
    ).eval()
    _en_indic_tok = AutoTokenizer.from_pretrained(EN_HI_MODEL, trust_remote_code=True)
    _en_indic_model = AutoModelForSeq2SeqLM.from_pretrained(
        EN_HI_MODEL, trust_remote_code=True, dtype=torch.float16
    ).eval()
    _ip = IndicProcessor(inference=True)
    _translation_loaded = True
    print("Translation models ready.")


def _generate_on_gpu(model, tokenizer, batch):
    """Move the model to the GPU for this one call, then release the GPU again."""
    if not torch.cuda.is_available():
        # CPU-only laptop / cloud: model.to("cuda") would raise "Torch not compiled with CUDA enabled",
        # so every Hindi question failed. Translate on the CPU instead (same model, same settings).
        inputs = tokenizer(batch, return_tensors="pt", padding=True, truncation=True)
        with torch.no_grad():
            outputs = model.generate(**inputs, max_length=256, use_cache=False)
        return tokenizer.batch_decode(outputs, skip_special_tokens=True)
    model.to("cuda")
    try:
        inputs = tokenizer(batch, return_tensors="pt", padding=True, truncation=True).to("cuda")
        with torch.no_grad():
            outputs = model.generate(**inputs, max_length=256, use_cache=False)
        return tokenizer.batch_decode(outputs.cpu(), skip_special_tokens=True)
    finally:
        model.to("cpu")
        torch.cuda.empty_cache()


def _split(text, limit=350):
    """Split into sentence-sized pieces (max ~limit characters). Long answers must be translated piece by
    piece: one big input is truncated by the model and the end of the answer is lost."""
    pieces = [p.strip() for p in re.split(r"(?<=[.!?\u0964])\s+(?=[A-Z0-9(\"\u201c\u0900-\u097F])|\n+", str(text).strip()) if p and p.strip()]
    chunks, current = [], ""
    for piece in pieces:
        if current and len(current) + 1 + len(piece) > limit:
            chunks.append(current)
            current = piece
        else:
            current = f"{current} {piece}".strip()
    if current:
        chunks.append(current)
    return chunks or [str(text)]


def _translate_all(text, src, tgt, model, tokenizer, post_lang, batch_size=4):
    chunks = _split(text)
    out = []
    for start in range(0, len(chunks), batch_size):
        batch = _ip.preprocess_batch(chunks[start:start + batch_size], src_lang=src, tgt_lang=tgt)
        decoded = _generate_on_gpu(model, tokenizer, batch)
        out.extend(_ip.postprocess_batch(decoded, lang=post_lang))
    return " ".join(out)


def translate_to_english(text, source_lang_code):
    """source_lang_code: 'hi' or 'ur' - pass 'en' to skip translation entirely."""
    if source_lang_code == "en":
        return text
    load_translation_models()
    return _translate_all(text, LANG_CODES[source_lang_code], "eng_Latn", _indic_en_model, _indic_en_tok, "eng_Latn")


def translate_from_english(text, target_lang_code):
    """target_lang_code: 'hi' or 'ur' - pass 'en' to skip translation entirely."""
    if target_lang_code == "en":
        return text
    load_translation_models()
    tgt = LANG_CODES[target_lang_code]
    return _translate_all(text, "eng_Latn", tgt, _en_indic_model, _en_indic_tok, tgt)


def translate_list_from_english(texts, target_lang_code):
    """Translate several short strings (e.g. section titles) in one batch. Returns a list of the same length."""
    texts = [str(t) for t in texts]
    if target_lang_code == "en" or not texts:
        return texts
    load_translation_models()
    tgt = LANG_CODES[target_lang_code]
    out = []
    for start in range(0, len(texts), 4):
        batch = _ip.preprocess_batch(texts[start:start + 4], src_lang="eng_Latn", tgt_lang=tgt)
        decoded = _generate_on_gpu(_en_indic_model, _en_indic_tok, batch)
        out.extend(_ip.postprocess_batch(decoded, lang=tgt))
    return out
