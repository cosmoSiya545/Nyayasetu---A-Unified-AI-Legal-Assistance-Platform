"""
Trains the DOMAIN classifier (tenant / consumer / harassment / rti / general_rights) on InLegalBERT embeddings.

It is used by pipeline.py (a) for questions in which no router keyword matched and (b) to break ties between
keyword domains.  Output: models/domain_classifier.pkl  +  models/domain_classifier_report.txt

Training data: domain_data.py (about 320 labelled questions, written by the project team's assistant, not real users).
Fair-test rule: any training sentence that also appears in questions.py (the 54-question test bank) is dropped, then the
bank's English questions are used as an untouched test set.

Run (from final_build\\src):   ..\\venv\\Scripts\\python.exe train_domain_classifier.py
"""
import os
import sys

import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import StratifiedKFold, cross_val_predict

import domain_data
import questions
from config import MODELS_DIR, EMBEDDING_MODEL

LABELS = {"tenant": domain_data.TENANT, "consumer": domain_data.CONSUMER, "harassment": domain_data.HARASSMENT,
          "rti": domain_data.RTI, "general_rights": domain_data.GENERAL}

# Bank test set: English questions only (Hindi ones are translated to English before classification).
BANK = [(q, ("general_rights" if dom == "general" else dom)) for (_c, q, dom, _e) in questions.Q
        if not any("ऀ" <= ch <= "ॿ" for ch in q)]
BANK_TEXT = {q.strip().lower() for q, _ in BANK}


def make_embedder():
    if "--fake" in sys.argv:   # plumbing test only (hashing bag-of-words); never used for the real classifier
        import re, zlib
        def embed(texts):
            out = np.zeros((len(texts), 512), dtype="float32")
            for i, t in enumerate(texts):
                for w in re.findall(r"[a-z0-9]+", t.lower()):
                    out[i, zlib.crc32(w.encode()) % 512] += 1
            return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12)
        return embed
    import torch
    from transformers import AutoModel, AutoTokenizer
    device = "cuda" if torch.cuda.is_available() else "cpu"
    tokenizer = AutoTokenizer.from_pretrained(EMBEDDING_MODEL)
    model = AutoModel.from_pretrained(EMBEDDING_MODEL).to(device).eval()

    def embed(texts):
        vectors = []
        for start in range(0, len(texts), 16):
            batch = texts[start:start + 16]
            enc = tokenizer(batch, return_tensors="pt", truncation=True, padding=True, max_length=128).to(device)
            with torch.no_grad():
                hidden = model(**enc).last_hidden_state
            mask = enc["attention_mask"].unsqueeze(-1)
            pooled = (hidden * mask).sum(dim=1) / mask.sum(dim=1).clamp(min=1)   # same pooling as pipeline._embed_text
            pooled = pooled.cpu().numpy().astype("float32")
            vectors.append(pooled / np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-12))
        return np.vstack(vectors)
    return embed


def main():
    texts, labels, dropped = [], [], 0
    for label, items in LABELS.items():
        for text in items:
            if text.strip().lower() in BANK_TEXT:
                dropped += 1
                continue
            texts.append(text)
            labels.append(label)
    print(f"Training sentences: {len(texts)} (dropped {dropped} that were in the test bank)")
    for label in LABELS:
        print(f"  {label}: {labels.count(label)}")

    embed = make_embedder()
    X = embed(texts)
    y = np.array(labels)

    report = []
    best_c, best_acc = None, -1
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    for c in (1, 10, 50):
        predicted = cross_val_predict(LogisticRegression(C=c, max_iter=3000, class_weight="balanced"), X, y, cv=folds)
        acc = float((predicted == y).mean())
        report.append(f"5-fold cross-validation accuracy, C={c}: {acc:.3f}")
        if acc > best_acc:
            best_c, best_acc, best_pred = c, acc, predicted
    report.append(f"\nChosen C={best_c}\n\nCross-validation report (training questions):\n" +
                  classification_report(y, best_pred, digits=3))
    classifier = LogisticRegression(C=best_c, max_iter=3000, class_weight="balanced").fit(X, y)

    # Untouched test: the English questions of the 54-question bank.
    bank_texts = [q for q, _ in BANK]
    bank_true = [d for _, d in BANK]
    probs = classifier.predict_proba(embed(bank_texts))
    bank_pred = [classifier.classes_[i] for i in probs.argmax(axis=1)]
    bank_acc = float(np.mean([a == b for a, b in zip(bank_pred, bank_true)]))
    report.append(f"\nHeld-out test on the English questions of the test bank: {sum(a == b for a, b in zip(bank_pred, bank_true))}"
                  f"/{len(bank_true)} = {bank_acc:.3f}")
    report.append("Misclassified bank questions:")
    for q, t, p, pr in zip(bank_texts, bank_true, bank_pred, probs.max(axis=1)):
        if t != p:
            report.append(f"  expected {t:14s} got {p:14s} ({pr:.2f})  {q}")
    labels_sorted = sorted(LABELS)
    report.append("\nConfusion matrix on the bank (rows=true, cols=predicted) " + str(labels_sorted))
    report.append(str(confusion_matrix(bank_true, bank_pred, labels=labels_sorted)))

    text = "\n".join(report)
    print(text)
    os.makedirs(MODELS_DIR, exist_ok=True)
    if "--fake" in sys.argv:
        print("\n--fake run: nothing saved.")
        return
    joblib.dump(classifier, os.path.join(MODELS_DIR, "domain_classifier.pkl"))
    with open(os.path.join(MODELS_DIR, "domain_classifier_report.txt"), "w", encoding="utf-8") as handle:
        handle.write(text)
    print(f"\nSaved models/domain_classifier.pkl and domain_classifier_report.txt")


if __name__ == "__main__":
    main()
