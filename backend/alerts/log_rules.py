from datetime import timedelta

import pandas as pd


def detect_server_errors(logs):
    """
    A03 : détecter plus de 20 erreurs HTTP 500
    dans une fenêtre de 5 minutes.
    Niveau : High.
    """

    alerts = []

    if logs.empty:
        return alerts

    df = logs.copy()

    df["http_status"] = pd.to_numeric(
        df["http_status"], errors="coerce"
    )

    date_column = "timestamp" if "timestamp" in df.columns else "@timestamp"

    df["event_date"] = pd.to_datetime(
        df[date_column], errors="coerce", utc=True
    )

    errors = df[
        (df["http_status"] >= 500)
        & df["event_date"].notna()
    ].copy()

    errors = errors.sort_values("event_date")

    dates = errors["event_date"].tolist()

    for start in range(len(dates)):
        end_date = dates[start] + timedelta(minutes=5)

        count = sum(
            dates[start] <= date <= end_date
            for date in dates
        )

        if count > 20:
            alerts.append({
                "rule_id": "A03",
                "rule_name": "Multiple server errors",
                "severity": "High",
                "message": (
                    f"{count} erreurs HTTP 500 détectées "
                    f"en 5 minutes."
                ),
                "event_count": count,
                "window_minutes": 5,
                "detected_at": end_date.isoformat()
            })
            break

    return alerts


def detect_high_response_time(logs):
    """
    A04 : détecter les temps de réponse supérieurs à 3000 ms.
    Niveau : Medium.
    """

    alerts = []

    if logs.empty:
        return alerts

    df = logs.copy()

    df["response_time"] = pd.to_numeric(
        df["response_time"], errors="coerce"
    )

    slow_logs = df[df["response_time"] > 3000]

    for _, row in slow_logs.iterrows():
        date_column = (
            "timestamp" if "timestamp" in df.columns else "@timestamp"
        )

        alerts.append({
            "rule_id": "A04",
            "rule_name": "High response time",
            "severity": "Medium",
            "message": (
                f"Temps de réponse élevé : "
                f"{row['response_time']} ms."
            ),
            "response_time": float(row["response_time"]),
            "service": str(row.get("service", "unknown")),
            "log_id": str(row.get("log_id", "")),
            "detected_at": str(row.get(date_column, ""))
        })

    return alerts
