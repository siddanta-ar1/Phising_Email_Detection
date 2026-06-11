"""Train and save both classifiers using synthetic data."""
import os
import sys

# Ensure project root is on the path regardless of cwd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score

from data.generate_data import generate_email_dataset, generate_url_dataset
from models.email_classifier import EmailClassifier
from models.url_classifier import URLClassifier
from utils.preprocess import clean_email_text
from utils.url_features import extract_url_features


def train_email_model(n_samples: int = 4000):
    print("=" * 60)
    print("EMAIL CLASSIFIER")
    print("=" * 60)
    print(f"Generating {n_samples} email samples...")
    df = generate_email_dataset(n_samples)

    X_train, X_test, y_train, y_test = train_test_split(
        df['text'].tolist(), df['label'].tolist(),
        test_size=0.2, random_state=42, stratify=df['label'],
    )
    print(f"Training on {len(X_train)} samples, evaluating on {len(X_test)}...")

    clf = EmailClassifier()
    clf.train(X_train, y_train)

    # Evaluate using the classifier's internal pipeline
    results = [clf.predict(t) for t in X_test]
    y_pred = [1 if r['prediction'] == 'phishing' else 0 for r in results]
    acc = accuracy_score(y_test, y_pred)
    print(f"\nAccuracy: {acc:.4f}")
    print(classification_report(y_test, y_pred, target_names=['Legitimate', 'Phishing']))

    clf.save()
    print("Email model saved to trained_models/email_model.pkl\n")
    return acc


def train_url_model(n_samples: int = 6000):
    print("=" * 60)
    print("URL CLASSIFIER")
    print("=" * 60)
    print(f"Generating {n_samples} URL samples...")
    df = generate_url_dataset(n_samples)

    X_train, X_test, y_train, y_test = train_test_split(
        df['url'].tolist(), df['label'].tolist(),
        test_size=0.2, random_state=42, stratify=df['label'],
    )
    print(f"Training on {len(X_train)} samples, evaluating on {len(X_test)}...")

    clf = URLClassifier()
    clf.train(X_train, y_train)

    # Evaluate
    feature_matrix = np.array([
        [extract_url_features(u)[k] for k in clf.feature_names]
        for u in X_test
    ], dtype=np.float64)
    X_scaled = clf.scaler.transform(feature_matrix)
    y_pred = clf.classifier.predict(X_scaled).tolist()

    acc = accuracy_score(y_test, y_pred)
    print(f"\nAccuracy: {acc:.4f}")
    print(classification_report(y_test, y_pred, target_names=['Legitimate', 'Phishing']))

    clf.save()
    print("URL model saved to trained_models/url_model.pkl\n")
    return acc


if __name__ == '__main__':
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    email_acc = train_email_model()
    url_acc = train_url_model()
    print("=" * 60)
    print("Training complete!")
    print(f"  Email classifier accuracy : {email_acc:.2%}")
    print(f"  URL   classifier accuracy : {url_acc:.2%}")
    print("Run 'streamlit run app.py' to launch the web UI.")
