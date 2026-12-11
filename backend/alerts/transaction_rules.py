from datetime import timedelta

import pandas as pd


def detect_payment_failures(transactions):
    """
    A01 : détecter plus de 10 paiements échoués
    dans une fenêtre de 5 minutes.
    Niveau : Critical.
    """

    alerts = []

    if transactions.empty:
        return alerts

    df = transactions.copy()

    df["payment_status"] = (
        df["payment_status"].astype(str).str.lower().str.strip()
    )
    df["transaction_date"] = pd.to_datetime(
        df["transaction_date"], errors="coerce"
    )

    failed = df[
        (df["payment_status"] == "failed")
        & df["transaction_date"].notna()
    ].copy()

    failed = failed.sort_values("transaction_date")

    for user_id, group in failed.groupby("user_id"):
        dates = group["transaction_date"].tolist()

        for start in range(len(dates)):
            end_date = dates[start] + timedelta(minutes=5)

            count = sum(
                dates[start] <= date <= end_date
                for date in dates
            )

            if count > 10:
                alerts.append({
                    "rule_id": "A01",
                    "rule_name": "Multiple payment failures",
                    "severity": "Critical",
                    "message": (
                        f"Plus de 10 paiements échoués en 5 minutes "
                        f"pour l'utilisateur {user_id}."
                    ),
                    "user_id": str(user_id),
                    "event_count": count,
                    "window_minutes": 5,
                    "detected_at": end_date.isoformat()
                })
                break

    return alerts


def detect_high_amounts(transactions):
    """
    A02 : détecter les transactions supérieures à 2000 TND.
    Niveau : High.
    """

    alerts = []

    if transactions.empty:
        return alerts

    df = transactions.copy()
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce")

    high_amounts = df[df["amount"] > 2000]

    for _, row in high_amounts.iterrows():
        alerts.append({
            "rule_id": "A02",
            "rule_name": "High transaction amount",
            "severity": "High",
            "message": (
                f"Transaction élevée de {row['amount']} TND "
                f"pour l'utilisateur {row['user_id']}."
            ),
            "transaction_id": str(row.get("transaction_id", "")),
            "user_id": str(row["user_id"]),
            "amount": float(row["amount"]),
            "detected_at": str(row["transaction_date"])
        })

    return alerts


def detect_rapid_transactions(transactions):
    """
    A05 : détecter au moins 5 transactions
    en moins de 2 minutes pour un même utilisateur.
    Niveau : High.
    """

    alerts = []

    if transactions.empty:
        return alerts

    df = transactions.copy()

    df["transaction_date"] = pd.to_datetime(
        df["transaction_date"], errors="coerce"
    )

    df = df.dropna(subset=["transaction_date"])
    df = df.sort_values("transaction_date")

    for user_id, group in df.groupby("user_id"):
        group = group.sort_values("transaction_date").reset_index(drop=True)
        dates = group["transaction_date"]

        for start in range(len(group)):
            end_date = dates.iloc[start] + timedelta(minutes=2)

            window = group[
                (dates >= dates.iloc[start])
                & (dates < end_date)
            ]

            if len(window) >= 5:
                alerts.append({
                    "rule_id": "A05",
                    "rule_name": "Rapid transactions",
                    "severity": "High",
                    "message": (
                        f"{len(window)} transactions en moins de 2 minutes "
                        f"pour l'utilisateur {user_id}."
                    ),
                    "user_id": str(user_id),
                    "event_count": len(window),
                    "window_minutes": 2,
                    "detected_at": end_date.isoformat()
                })
                break

    return alerts
