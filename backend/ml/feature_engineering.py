import pandas as pd


FEATURE_COLUMNS = [
    "amount",
    "user_transaction_count",
    "time_since_last_transaction",
    "user_failed_payment_count",
    "transaction_hour"
]


def build_features(dataframe):
    """
    Prépare les variables nécessaires à Isolation Forest.

    Retourne :
        features : DataFrame contenant les cinq variables.
        transactions : DataFrame enrichi avec les variables calculées.
    """

    required_columns = [
        "transaction_id",
        "user_id",
        "amount",
        "payment_status",
        "transaction_date"
    ]

    if dataframe.empty:
        raise ValueError("Aucune transaction disponible.")

    missing_columns = [
        col for col in required_columns
        if col not in dataframe.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Colonnes manquantes : {missing_columns}"
        )

    df = dataframe.copy()

    # Conversion des types
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
    df["transaction_date"] = pd.to_datetime(
        df["transaction_date"],
        errors="coerce"
    )

    # Suppression des lignes non exploitables
    df = df.dropna(
        subset=[
            "transaction_id",
            "user_id",
            "amount",
            "payment_status",
            "transaction_date"
        ]
    )

    df = df.drop_duplicates(subset=["transaction_id"])

    if df.empty:
        raise ValueError("Aucune transaction valide après nettoyage.")

    # Normalisation du statut
    df["payment_status"] = (
        df["payment_status"].astype(str).str.lower().str.strip()
    )

    # Ordre chronologique par utilisateur
    df = df.sort_values(
        ["user_id", "transaction_date", "transaction_id"]
    ).copy()

    # 1. Nombre de transactions par utilisateur
    df["user_transaction_count"] = (
        df.groupby("user_id")["transaction_id"].transform("count")
    )

    # 2. Temps écoulé depuis la transaction précédente
    time_difference = (
        df.groupby("user_id")["transaction_date"].diff()
        .dt.total_seconds() / 60
    )

    df["time_since_last_transaction"] = (
        time_difference.fillna(0).clip(lower=0)
    )

    # 3. Nombre de paiements échoués par utilisateur
    df["is_failed"] = (
        df["payment_status"] == "failed"
    ).astype(int)

    df["user_failed_payment_count"] = (
        df.groupby("user_id")["is_failed"].transform("sum")
    )

    # 4. Heure de la transaction
    df["transaction_hour"] = df["transaction_date"].dt.hour

    # Vérification des variables numériques
    features = df[FEATURE_COLUMNS].replace(
        [float("inf"), float("-inf")],
        0
    )

    features = features.fillna(0)

    return features, df
