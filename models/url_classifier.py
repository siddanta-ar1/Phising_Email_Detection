import os
import numpy as np
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler

from utils.url_features import extract_url_features


class URLClassifier:
    MODEL_PATH = 'trained_models/url_model.pkl'

    def __init__(self):
        self.scaler = None
        self.classifier = None
        self.feature_names: list = []
        self.is_trained = False

    # ------------------------------------------------------------------
    # Training
    # ------------------------------------------------------------------
    def _to_matrix(self, urls: list) -> np.ndarray:
        feature_dicts = [extract_url_features(u) for u in urls]
        if not self.feature_names:
            self.feature_names = list(feature_dicts[0].keys())
        rows = [[d[k] for k in self.feature_names] for d in feature_dicts]
        return np.array(rows, dtype=np.float64)

    def train(self, urls: list, labels: list):
        X_raw = self._to_matrix(urls)
        self.scaler = StandardScaler()
        X = self.scaler.fit_transform(X_raw)

        self.classifier = RandomForestClassifier(
            n_estimators=200,
            max_depth=20,
            min_samples_split=5,
            class_weight='balanced',
            random_state=42,
            n_jobs=-1,
        )
        self.classifier.fit(X, labels)
        self.is_trained = True

    # ------------------------------------------------------------------
    # Prediction
    # ------------------------------------------------------------------
    def predict(self, url: str) -> dict:
        if not self.is_trained:
            raise RuntimeError("Model not trained. Run train.py first.")
        features = extract_url_features(url)
        X_raw = np.array([[features[k] for k in self.feature_names]], dtype=np.float64)
        X = self.scaler.transform(X_raw)
        pred = int(self.classifier.predict(X)[0])
        proba = self.classifier.predict_proba(X)[0]

        importances = self.classifier.feature_importances_
        feature_importance = {
            name: float(imp)
            for name, imp in sorted(
                zip(self.feature_names, importances),
                key=lambda x: -x[1]
            )
        }

        return {
            'prediction': 'phishing' if pred == 1 else 'legitimate',
            'phishing_probability': float(proba[1]),
            'legitimate_probability': float(proba[0]),
            'confidence': float(max(proba)),
            'features': features,
            'feature_importances': feature_importance,
        }

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------
    def save(self):
        os.makedirs('trained_models', exist_ok=True)
        joblib.dump({
            'scaler': self.scaler,
            'classifier': self.classifier,
            'feature_names': self.feature_names,
        }, self.MODEL_PATH)

    def load(self):
        data = joblib.load(self.MODEL_PATH)
        self.scaler = data['scaler']
        self.classifier = data['classifier']
        self.feature_names = data['feature_names']
        self.is_trained = True

    @classmethod
    def is_available(cls) -> bool:
        return os.path.exists(cls.MODEL_PATH)
