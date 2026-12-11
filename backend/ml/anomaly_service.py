from backend.ml.data_loader import load_transactions
from backend.ml.feature_engineering import build_features
from backend.ml.isolation_forest import TransactionAnomalyDetector


class AnomalyDetectionService:

    def __init__(self, contamination=0.05):
        self.detector = TransactionAnomalyDetector(
            contamination=contamination
        )

    def analyze_transactions(self):
        """Analyse les transactions depuis Elasticsearch."""

        # 1. Charger les transactions
        transactions = load_transactions()

        if transactions.empty:
            return {
                "success": True,
                "total_transactions": 0,
                "anomalies_count": 0,
                "normal_count": 0,
                "anomaly_rate": 0,
                "anomalies": []
            }

        # 2. Préparer les variables
        features, clean_transactions = build_features(
            transactions
        )

        # 3. Entraîner le modèle
        self.detector.train(features)

        # 4. Détecter les anomalies
        results = self.detector.predict(features)

        # 5. Sauvegarder le modèle
        self.detector.save()

        # 6. Ajouter les informations métier
        results = results.copy()

        results["transaction_id"] = (
            clean_transactions["transaction_id"].values
        )

        results["user_id"] = (
            clean_transactions["user_id"].values
        )

        results["amount"] = (
            clean_transactions["amount"].values
        )

        results["payment_status"] = (
            clean_transactions["payment_status"].values
        )

        results["transaction_date"] = (
            clean_transactions["transaction_date"]
            .astype(str).values
        )

        # 7. Préparer les transactions suspectes
        suspicious = results[
            results["is_anomaly"]
        ].copy()

        anomalies = suspicious[
            [
                "transaction_id",
                "user_id",
                "amount",
                "payment_status",
                "transaction_date",
                "anomaly_score",
                "anomaly_label"
            ]
        ].to_dict(orient="records")

        total = len(results)
        anomaly_count = len(anomalies)

        return {
            "success": True,
            "total_transactions": total,
            "anomalies_count": anomaly_count,
            "normal_count": total - anomaly_count,
            "anomaly_rate": round(
                (anomaly_count / total) * 100, 2
            ),
            "anomalies": anomalies
        }
