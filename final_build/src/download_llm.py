"""Resumable download of the Mistral weights only (about 14.5 GB). Safe to stop with Ctrl+C and run again.
Run from final_build\\src:   ..\\venv\\Scripts\\python.exe download_llm.py
Only the files the service really needs are requested (the PyTorch .bin index is not needed and, on Windows
without Developer Mode, made the earlier run end with a symlink error AFTER the weights had finished)."""
import os
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
from huggingface_hub import snapshot_download

path = snapshot_download(
    "mistralai/Mistral-7B-Instruct-v0.2",
    allow_patterns=["model-0000*-of-00003.safetensors", "model.safetensors.index.json", "config.json",
                    "generation_config.json", "tokenizer.json", "tokenizer.model", "tokenizer_config.json",
                    "special_tokens_map.json", "chat_template.jinja"],
)
print("Done:", path)
