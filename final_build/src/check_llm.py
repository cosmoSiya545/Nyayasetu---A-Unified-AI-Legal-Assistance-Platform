"""Shows whether the Mistral-7B-Instruct-v0.2 weights in the Hugging Face cache are complete.
Run from final_build\\src:   ..\\venv\\Scripts\\python.exe check_llm.py"""
import os
from huggingface_hub import constants

REPO = "models--mistralai--Mistral-7B-Instruct-v0.2"
# name -> minimum size in bytes (the real files are 4.94 GB, 5.00 GB and 4.54 GB)
SHARDS = {"model-00001-of-00003.safetensors": 4.9e9, "model-00002-of-00003.safetensors": 4.95e9,
          "model-00003-of-00003.safetensors": 4.5e9}
root = os.path.join(constants.HF_HUB_CACHE, REPO)
print("Cache folder:", root)
if not os.path.isdir(root):
    raise SystemExit("Not found. Nothing has been downloaded to this cache.")

snaps = os.path.join(root, "snapshots")
found = {}
for snap in os.listdir(snaps) if os.path.isdir(snaps) else []:
    for f in os.listdir(os.path.join(snaps, snap)):
        found[f] = os.path.join(snaps, snap, f)

ok = True
print("\nweight files:")
for name, minimum in SHARDS.items():
    path = found.get(name)
    size = os.path.getsize(path) if path and os.path.exists(path) else 0
    good = size >= minimum
    ok &= good
    print(f"  {'OK     ' if good else 'MISSING'} {name}  {size / 1e9:.2f} GB")

blobs = os.path.join(root, "blobs")
left = [n for n in os.listdir(blobs) if n.endswith(".incomplete")] if os.path.isdir(blobs) else []
if left:
    print(f"\nNote: {len(left)} leftover partial file(s) in blobs. Harmless if all three weight files are OK above.")
print("refs/main present:", os.path.exists(os.path.join(root, "refs", "main")))
print()
if ok:
    print("COMPLETE: all 3 weight files are present. Restart Terminal 1 and the service will load the model.")
else:
    print("INCOMPLETE. Run:  ..\\venv\\Scripts\\python.exe download_llm.py   (it resumes where it stopped)")
