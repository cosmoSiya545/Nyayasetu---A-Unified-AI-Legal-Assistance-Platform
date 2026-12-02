"""
Mistral calls for the document modernizer, kept apart from generate.py so that file
does not need to change. Uses the model that generate.load_llm() already loaded.

  rewrite_one(text, strictness)    one section (same signature as before)
  rewrite_batch(texts, strictness) several sections in ONE generate() call.
                                   On a GPU, decoding is limited by memory reads, so a
                                   batch of 4 takes much less than 4x as long as one.
"""
import re
import time

_RULES = (
    "Rewrite the legal text below in simple, modern English that an ordinary person can "
    "understand. Rules: keep EVERY number, amount, date, name, address, section or clause "
    "reference exactly as written. Keep every sentence: do not summarise, shorten or merge "
    "sentences, and do not skip anything. Do not add, remove, or reinterpret any obligation, "
    "right, condition, or exception. Keep every 'not', 'no', 'never' and 'without'. Do not give "
    "advice or opinions. If a word looks misspelled because of a scanning error, correct it "
    "quietly. Output ONLY the rewritten text: no introduction, no notes, no comments, and "
    "nothing in brackets that talks about your own rewrite."
)
_STRICT = (" IMPORTANT: your previous attempt changed or dropped details. Stay as close to the "
           "original wording and structure as possible, changing only archaic words and very "
           "long sentences.")

# Things the model sometimes appends about its own work, e.g.
# "(No addition, removal, or interpretation of any obligation ... is made.)"
_META = re.compile(
    r"\s*[\(\[][^()\[\]]*\b(?:no (?:advice|addition|opinion)|addition, removal|rewritten|"
    r"rewrite|simplified|original text|as written|no further text|interpretation of any)\b"
    r"[^()\[\]]*[\)\]]", re.IGNORECASE)
_LEAD = re.compile(r"^(?:sure[,!. ]*)?(?:here(?:'s| is| are)[^\n:]*:)\s*", re.IGNORECASE)


def clean_output(text):
    text = _LEAD.sub("", (text or "").strip())
    text = _META.sub("", text)
    return text.strip()


def _prompt(text, strictness):
    return f"{_RULES}{_STRICT if strictness else ''}\n\nLegal text:\n{text}"


def _max_new(texts):
    return min(700, max(120, max(len(t) for t in texts) // 3 + 60))


def rewrite_one(text, strictness=0):
    import generate as g
    if g._model is None:
        raise RuntimeError("Call load_llm() before rewriting")
    if getattr(g, "REMOTE", False):
        started = time.perf_counter()
        result = clean_output(g.chat([{"role": "user", "content": _prompt(text, strictness)}],
                                     max_tokens=_max_new([text])))
        print(f"Rewrite of {len(text)} chars took {time.perf_counter() - started:.1f}s (remote backend).")
        return result
    import torch
    tok, model = g._tokenizer, g._model
    ids = tok.apply_chat_template([{"role": "user", "content": _prompt(text, strictness)}],
                                  tokenize=True, add_generation_prompt=True,
                                  return_tensors="pt").to(model.device)
    started = time.perf_counter()
    with torch.inference_mode():
        out = model.generate(input_ids=ids, attention_mask=torch.ones_like(ids),
                             max_new_tokens=_max_new([text]), do_sample=False, use_cache=True,
                             eos_token_id=tok.eos_token_id, pad_token_id=tok.pad_token_id)
    result = clean_output(tok.decode(out[0][ids.shape[-1]:], skip_special_tokens=True))
    print(f"Rewrite of {len(text)} chars took {time.perf_counter() - started:.1f}s.")
    return result


def rewrite_batch(texts, strictness=0):
    """Rewrite several sections at once; returns a list in the same order."""
    import generate as g
    if g._model is None:
        raise RuntimeError("Call load_llm() before rewriting")
    if getattr(g, "REMOTE", False):                     # the API takes one request at a time
        return [rewrite_one(t, strictness) for t in texts]
    import torch
    tok, model = g._tokenizer, g._model
    tok.padding_side = "left"          # decoder-only models must be padded on the left
    prompts = [tok.apply_chat_template([{"role": "user", "content": _prompt(t, strictness)}],
                                       tokenize=False, add_generation_prompt=True) for t in texts]
    enc = tok(prompts, return_tensors="pt", padding=True, add_special_tokens=False).to(model.device)
    started = time.perf_counter()
    with torch.inference_mode():
        out = model.generate(**enc, max_new_tokens=_max_new(texts), do_sample=False, use_cache=True,
                             eos_token_id=tok.eos_token_id, pad_token_id=tok.pad_token_id)
    width = enc["input_ids"].shape[-1]
    results = [clean_output(tok.decode(row[width:], skip_special_tokens=True)) for row in out]
    print(f"Rewrote {len(texts)} sections in one batch in {time.perf_counter() - started:.1f}s.")
    return results
