"""
Step 6 — Answer generation using Llama 2 (falls back to Mistral-7B
if Llama 2 access isn't approved yet — same interface either way).
"""
import json
import os
import time
import urllib.request

try:                                    # only needed for the local (GPU) backend
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
except Exception:                       # remote backend on a machine without them: fine
    torch = None
from config import LLM_MODEL, LLM_FALLBACK_MODEL

# LLM_BACKEND=local  (default) : Mistral loaded in this process, 4-bit on an NVIDIA GPU (unchanged).
# LLM_BACKEND=openai           : Mistral served elsewhere through an OpenAI-compatible HTTP API. Use this on a
#                                laptop without a GPU with Ollama (runs Mistral-7B on the CPU, offline), or with
#                                a hosted API. Settings: LLM_API_BASE, LLM_API_MODEL, LLM_API_KEY (optional).
BACKEND = os.environ.get("LLM_BACKEND", "local").lower()
REMOTE = BACKEND in ("openai", "ollama")
API_BASE = os.environ.get("LLM_API_BASE", "http://localhost:11434/v1").rstrip("/")
API_MODEL = os.environ.get("LLM_API_MODEL", "mistral:7b-instruct-v0.2-q4_K_M")
API_KEY = os.environ.get("LLM_API_KEY", "")
API_TIMEOUT = float(os.environ.get("LLM_API_TIMEOUT", "600"))


def _http(path, body=None):
    headers = {"Content-Type": "application/json"}
    if API_KEY:
        headers["Authorization"] = f"Bearer {API_KEY}"
    req = urllib.request.Request(API_BASE + path, headers=headers,
                                 data=None if body is None else json.dumps(body).encode("utf-8"),
                                 method="GET" if body is None else "POST")
    with urllib.request.urlopen(req, timeout=API_TIMEOUT) as response:
        return json.loads(response.read().decode("utf-8"))


def chat(messages, max_tokens=120):
    """One greedy chat completion from the remote Mistral. Returns the text."""
    out = _http("/chat/completions", {"model": API_MODEL, "messages": messages, "max_tokens": max_tokens,
                                      "temperature": 0, "stream": False})
    return (out["choices"][0]["message"]["content"] or "").strip()


def _load_remote():
    global _model
    try:
        names = [m.get("id") for m in _http("/models").get("data", [])]
    except Exception as error:
        raise RuntimeError(f"Language-model server not reachable at {API_BASE} ({error}). "
                           "Start Ollama (or your API) first.")
    if API_MODEL not in names and not any(str(n).startswith(API_MODEL.split(":")[0]) for n in names):
        print(f"[WARN] Model '{API_MODEL}' not listed by the server ({names[:5]}). "
              f"Run:  ollama pull {API_MODEL}")
    _model = "remote"
    print(f"Language model: {API_MODEL} via {API_BASE} (remote/CPU backend). Generation model ready.")

_tokenizer = None
_model = None


def load_llm(use_fallback=False):
    global _tokenizer, _model
    if REMOTE:
        return _load_remote()
    model_name = LLM_FALLBACK_MODEL if use_fallback else LLM_MODEL

    _tokenizer = AutoTokenizer.from_pretrained(model_name, use_fast=False)
    if _tokenizer.pad_token_id is None:
     _tokenizer.pad_token = _tokenizer.eos_token

    if torch.cuda.is_available():
        bnb_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_compute_dtype=torch.float16,
            bnb_4bit_quant_type="nf4",
        )
        print(f"Loading {model_name} in 4-bit GPU mode...")
        _model = AutoModelForCausalLM.from_pretrained(
            model_name,
            quantization_config=bnb_config,
            device_map="auto",
        )
    else:
        print(f"Loading {model_name} in CPU mode...")
        _model = AutoModelForCausalLM.from_pretrained(
            model_name,
            torch_dtype=torch.float32,
            low_cpu_mem_usage=True,
        )

    _model.eval()
    print("Generation model ready.")


def generate_answer(query, retrieved_chunks, max_new_tokens=120):
    if _model is None:
        raise RuntimeError("Call load_llm() before generate_answer()")

    context = "\n\n".join(
        f"[Source: {c['source']}]\n{c['text']}" for c in retrieved_chunks
    )

    messages = [
        {
            "role": "system",
            "content": (
                "You are a legal-information assistant. Answer only from the "
                "provided legal sources. Cite the relevant source for every legal "
                "claim. If the sources do not contain the answer, say so clearly. "
                "Do not guess or give unsupported legal advice."
            ),
        },
        {
            "role": "user",
            "content": f"Legal sources:\n{context}\n\nQuestion: {query}",
        },
    ]

    if REMOTE:
        started = time.perf_counter()
        print("Generating legal answer (remote backend)...")
        answer = chat(messages, max_tokens=max_new_tokens)
        print(f"Generation completed in {time.perf_counter() - started:.1f}s.")
        return answer

    input_ids = _tokenizer.apply_chat_template(
        messages,
        tokenize=True,
        add_generation_prompt=True,
        return_tensors="pt",
    ).to(_model.device)

    started = time.perf_counter()
    print("Generating legal answer...")

    with torch.inference_mode():
        outputs = _model.generate(
            input_ids=input_ids,
            attention_mask=torch.ones_like(input_ids),
            max_new_tokens=max_new_tokens,
            do_sample=False,
            use_cache=True,
            eos_token_id=_tokenizer.eos_token_id,
            pad_token_id=_tokenizer.pad_token_id,
        )

    generated_ids = outputs[0][input_ids.shape[-1]:]
    answer = _tokenizer.decode(generated_ids, skip_special_tokens=True).strip()

    elapsed = time.perf_counter() - started
    print(f"Generation completed in {elapsed:.1f}s ({len(generated_ids)} tokens).")

    return answer


def rewrite_plain_language(text, strictness=0, max_new_tokens=None):
    """
    Rewrite one paragraph of an old/archaic legal document in plain English.
    Used by modernize.py, which verifies the result before showing it.
    strictness 0 = normal, 1 = stricter (used on a retry).
    """
    import re

    if _model is None:
        raise RuntimeError("Call load_llm() before rewrite_plain_language()")

    instructions = (
        "Rewrite the legal text below in simple, modern English that an ordinary person "
        "can understand. Rules: keep EVERY number, amount, date, name, address, section or "
        "clause reference exactly as written. Do not add, remove, or reinterpret any "
        "obligation, right, condition, or exception. Keep every 'not', 'no', 'never' and "
        "'without'. Do not give advice or opinions. Output only the rewritten text, with no "
        "introduction or explanation."
    )
    if strictness:
        instructions += (
            " IMPORTANT: your previous attempt changed or dropped details. Stay as close to "
            "the original wording and structure as possible, changing only archaic words and "
            "very long sentences."
        )

    # Instruction goes in the user turn only (some Mistral chat templates reject a system role).
    messages = [{"role": "user", "content": f"{instructions}\n\nLegal text:\n{text}"}]
    if REMOTE:
        import re as _re
        if max_new_tokens is None:
            max_new_tokens = min(600, max(120, len(text) // 3 + 60))
        result = chat(messages, max_tokens=max_new_tokens)
        return _re.sub(r"^(?:sure[,!. ]*)?(?:here(?:'s| is| are)[^\n:]*:)\s*", "", result, flags=_re.IGNORECASE)
    input_ids = _tokenizer.apply_chat_template(
        messages, tokenize=True, add_generation_prompt=True, return_tensors="pt",
    ).to(_model.device)

    if max_new_tokens is None:
        max_new_tokens = min(600, max(120, len(text) // 3 + 60))

    started = time.perf_counter()
    print(f"Rewriting paragraph ({len(text)} chars, strictness {strictness})...")
    with torch.inference_mode():
        outputs = _model.generate(
            input_ids=input_ids,
            attention_mask=torch.ones_like(input_ids),
            max_new_tokens=max_new_tokens,
            do_sample=False,
            use_cache=True,
            eos_token_id=_tokenizer.eos_token_id,
            pad_token_id=_tokenizer.pad_token_id,
        )
    generated = outputs[0][input_ids.shape[-1]:]
    result = _tokenizer.decode(generated, skip_special_tokens=True).strip()
    # Drop a chatty lead-in such as "Here is the simplified text:".
    result = re.sub(r"^(?:sure[,!. ]*)?(?:here(?:'s| is| are)[^\n:]*:)\s*", "", result,
                    flags=re.IGNORECASE)
    print(f"Rewrite completed in {time.perf_counter() - started:.1f}s.")
    return result
