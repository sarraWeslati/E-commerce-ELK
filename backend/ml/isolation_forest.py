import os
import joblib
import pandas as pd

from sklearn.ensemble import IsolationForest

from backend.ml.feature_engineering import FEATURE_COLUMNS


MODEL_PATH = os.path.join(
    os.path.dirname(__file__),
    "..",
    "models",
    "isolation_forest.pkl"
)


class TransactionAnomalyDetector:

    def __init__(
        self,
        contamination=0.05,
        random_state=42
    ):
        self.model = IsolationForest(
            n_estimators=200,
            contamination=contamination,
            random_state=random_state,
            n_jobs=-1
        )

    def train(self, features):
        """Entraîne le modèle Isolation Forest."""

        self._validate_features(features)

        if len(features) < 2:
            raise ValueError(
                "Au moins deux transactions sont nécessaires."
            )

        self.model.fit(features[FEATURE_COLUMNS])

        return self

    def predict(self, features):
        """Détecte les transactions anormales."""

        self._validate_features(features)

        predictions = self.model.predict(
            features[FEATURE_COLUMNS]
        )

        scores = self.model.decision_function(
            features[FEATURE_COLUMNS]
        )

        results = features.copy()

        results["anomaly_prediction"] = predictions

        results["is_anomaly"] = (
            results["anomaly_prediction"] == -1
        )

        results["anomaly_score"] = -scores

        results["anomaly_label"] = results["is_anomaly"].map({
            True: "suspect",
            False: "normal"
        })

        return results

    def save(self, path=MODEL_PATH):
        """Sauvegarde le modèle entraîné."""

        if not hasattr(self.model, "offset_"):
            raise RuntimeError(
                "Le modèle doit être entraîné avant sa sauvegarde."
            )

        os.makedirs(os.path.dirname(path), exist_ok=True)

        joblib.dump(self.model, path)

        print(f"[INFO] Modèle sauvegardé : {path}")

    def load(self, path=MODEL_PATH):
        """Recharge un modèle existant."""

        if not os.path.exists(path):
            raise FileNotFoundError(
                f"Modèle introuvable : {path}"
            )

        self.model = joblib.load(path)

        print(f"[INFO] Modèle chargé : {path}")

        return self

    @staticmethod
    def _validate_features(features):
        """Vérifie la présence des variables nécessaires."""

        if features.empty:
            raise ValueError("Aucune donnée à analyser.")

        missing = [
            column for column in FEATURE_COLUMNS
            if column not in features.columns
        ]

        if missing:
            raise ValueError(
                f"Variables manquantes : {missing}"
            )

        if not features[FEATURE_COLUMNS].apply(
            pd.to_numeric,
            errors="coerce"
        ).notna().all().all():
            raise ValueError(
                "Les variables doivent contenir uniquement "
                "des valeurs numériques valides."
            )
