import os
import numpy as np
import joblib
from scipy.sparse import csr_matrix, hstack
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.base import BaseEstimator, TransformerMixin

from utils.preprocess import clean_email_text, extract_email_features


class _NumericalFeatureExtractor(BaseEstimator, TransformerMixin):
    def fit(self, X, y=None):
        return self

    def transform(self, X):
        rows = [list(extract_email_features(t).values()) for t in X]
        arr = np.array(rows, dtype=np.float64)
        # Replace any NaN/inf
        arr = np.nan_to_num(arr, nan=0.0, posinf=0.0, neginf=0.0)
        return arr


class EmailClassifier:
    MODEL_PATH = 'trained_models/email_model.pkl'

    def __init__(self):
        self.tfidf = None
        self.scaler = None
        self.classifier = None
        self.is_trained = False

    # ------------------------------------------------------------------
    # Training
    # ------------------------------------------------------------------
    def train(self, texts: list, labels: list):
        cleaned = [clean_email_text(t) for t in texts]

        self.tfidf = TfidfVectorizer(
            max_features=20000,
            ngram_range=(1, 3),
            min_df=2,
            sublinear_tf=True,
        )
        X_tfidf = self.tfidf.fit_transform(cleaned)

        extractor = _NumericalFeatureExtractor()
        X_num_raw = extractor.transform(cleaned)
        self.scaler = StandardScaler()
        X_num = csr_matrix(self.scaler.fit_transform(X_num_raw))

        X = hstack([X_tfidf, X_num])

        self.classifier = LogisticRegression(
            C=1.0,
            max_iter=2000,
            class_weight='balanced',
            solver='lbfgs',
            random_state=42,
        )
        self.classifier.fit(X, labels)
        self.is_trained = True

    # ------------------------------------------------------------------
    # Prediction
    # ------------------------------------------------------------------
    def _build_matrix(self, texts: list):
        cleaned = [clean_email_text(t) for t in texts]
        X_tfidf = self.tfidf.transform(cleaned)
        extractor = _NumericalFeatureExtractor()
        X_num_raw = extractor.transform(cleaned)
        X_num = csr_matrix(self.scaler.transform(X_num_raw))
        return hstack([X_tfidf, X_num]), cleaned

    def predict(self, text: str) -> dict:
        if not self.is_trained:
            raise RuntimeError("Model not trained. Run train.py first.")
        X, cleaned = self._build_matrix([text])
        pred = int(self.classifier.predict(X)[0])
        proba = self.classifier.predict_proba(X)[0]

        # Top contributing TF-IDF tokens for explanation
        n_tfidf = len(self.tfidf.vocabulary_)
        tfidf_coef = self.classifier.coef_[0][:n_tfidf]
        tfidf_vec = self.tfidf.transform(cleaned)
        token_scores = (tfidf_vec.toarray()[0] * tfidf_coef)
        vocab_inv = {v: k for k, v in self.tfidf.vocabulary_.items()}
        top_idx = np.argsort(token_scores)[::-1][:10]
        top_tokens = [
            {'word': vocab_inv.get(i, '?'), 'score': float(token_scores[i])}
            for i in top_idx if token_scores[i] > 0
        ]

        return {
            'prediction': 'phishing' if pred == 1 else 'legitimate',
            'phishing_probability': float(proba[1]),
            'legitimate_probability': float(proba[0]),
            'confidence': float(max(proba)),
            'top_phishing_tokens': top_tokens,
        }

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------
    def save(self):
        os.makedirs('trained_models', exist_ok=True)
        joblib.dump({
            'tfidf': self.tfidf,
            'scaler': self.scaler,
            'classifier': self.classifier,
        }, self.MODEL_PATH)

    def load(self):
        data = joblib.load(self.MODEL_PATH)
        self.tfidf = data['tfidf']
        self.scaler = data['scaler']
        self.classifier = data['classifier']
        self.is_trained = True

    @classmethod
    def is_available(cls) -> bool:
        return os.path.exists(cls.MODEL_PATH)
