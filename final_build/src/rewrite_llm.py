"""
Plain-language rewrite of one clause with the already-loaded Mistral model (used by modernize.py).
Kept in its own file so that generate.py (the answer generator that already works) is not touched.
"""
try:
    import torch
except Exception:
    torch = None

import generate as _gen

_REWRITE_SYSTEM = (
    "You rewrite legal text in plain, modern English for an ordinary reader. Rules: keep every number, date, amount, "
    "name, party, deadline and condition exactly as written; keep every 'not', 'no' and 'without'; keep the difference "
    "between 'must', 'may' and 'must not'; do not add, explain or leave out anything; do not give advice. "
    "Output only the rewritten text."
)


def rewrite_plain_language(clause, strict=False):
    """Plain-language rewrite of ONE clause with the loaded LLM. The caller checks the result (modernize.py)."""
    if _gen._model is None:
        raise RuntimeError("Call load_llm() before rewrite_plain_language()")
    system = _REWRITE_SYSTEM
    if strict:
        system += (" Your previous rewrite changed the meaning. Stay as close to the original sentence structure as "
                   "possible and change only archaic or difficult words.")
    messages = [{"role": "user", "content": f"{system}\n\nText:\n{clause}"}]   # Mistral has no system role
    if getattr(_gen, "REMOTE", False):
        return _gen.chat(messages, max_tokens=min(360, max(60, int(len(clause.split()) * 1.8) + 20)))
    input_ids = _gen._tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=True,
                                               return_tensors="pt").to(_gen._model.device)
    limit = min(360, max(60, int(len(clause.split()) * 1.8) + 20))
    with torch.inference_mode():
        outputs = _gen._model.generate(input_ids=input_ids, attention_mask=torch.ones_like(input_ids),
                                  max_new_tokens=limit, do_sample=False, use_cache=True,
                                  eos_token_id=_gen._tokenizer.eos_token_id, pad_token_id=_gen._tokenizer.pad_token_id)
    return _gen._tokenizer.decode(outputs[0][input_ids.shape[-1]:], skip_special_tokens=True).strip()
