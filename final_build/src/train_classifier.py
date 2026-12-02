"""
Step 5 — Train the query complexity + domain classifier.
Bootstraps labels from the BNS/BNSS/BSA QA dataset's question_type field.

Run: python src/train_classifier.py
"""
import json
import os
import numpy as np
import torch
from transformers import AutoTokenizer, AutoModel
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
import joblib
from config import RAW_DIR, MODELS_DIR, EMBEDDING_MODEL

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

QUESTION_TYPE_TO_COMPLEXITY = {
    "definitional_topic": "simple",
    "definitional_section": "simple",
    "elements": "medium",
    "exceptions": "medium",
    "scenario": "complex",
    "consequence": "complex",
}


def main():
    tokenizer = AutoTokenizer.from_pretrained(EMBEDDING_MODEL)
    model = AutoModel.from_pretrained(EMBEDDING_MODEL).to(DEVICE)
    model.eval()

    def embed_text(text):
        inputs = tokenizer(text, return_tensors="pt", truncation=True,
                            padding=True, max_length=512).to(DEVICE)
        with torch.no_grad():
            outputs = model(**inputs)
        return outputs.last_hidden_state.mean(dim=1).cpu().numpy()[0]

    qa_path = os.path.join(RAW_DIR, "criminal_law_qa.jsonl")
    queries, labels = [], []
    with open(qa_path, encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            qtype = row.get("question_type")
            if qtype in QUESTION_TYPE_TO_COMPLEXITY:
                queries.append(row["question"])
                labels.append(QUESTION_TYPE_TO_COMPLEXITY[qtype])

    print(f"Training on {len(queries)} labelled queries")
    print("NOTE: this trains COMPLEXITY only, using criminal-law questions.")
    print("Domain classification currently defaults to keyword-based routing")
    print("in pipeline.py — extend with your own labelled RTI / general_rights /")
    print("society_law example queries for a real domain classifier.")

    X = np.array([embed_text(q) for q in queries])
    X_train, X_test, y_train, y_test = train_test_split(
        X, labels, test_size=0.2, random_state=42
    )

    clf = LogisticRegression(max_iter=1000)
    clf.fit(X_train, y_train)

    print("\n--- Validation report ---")
    print(classification_report(y_test, clf.predict(X_test)))

    joblib.dump(clf, os.path.join(MODELS_DIR, "complexity_classifier.pkl"))
    print(f"Saved to {os.path.join(MODELS_DIR, 'complexity_classifier.pkl')}")


if __name__ == "__main__":
    main()
