"""
Step 1a — Pull Hugging Face datasets straight into data/raw/.
Run this first: python src/pull_hf_datasets.py
"""
import os
from datasets import load_dataset
from config import RAW_DIR, HF_DATASETS

def main():
    os.makedirs(RAW_DIR, exist_ok=True)
    for repo_id, domain, out_name in HF_DATASETS:
        print(f"Downloading {repo_id} ...")
        try:
            ds = load_dataset(repo_id, split="train")
            out_path = os.path.join(RAW_DIR, out_name)
            # Convert directly via pandas to bypass dataset column-cast strictness
            df = ds.to_pandas()
            df.to_json(out_path, orient="records", lines=True, force_ascii=False)
            print(f"  -> saved {len(df)} rows to {out_path}")
        except Exception as e:
            print(f"  [ERROR] Failed to process {repo_id}: {e}")

if __name__ == "__main__":
    main()