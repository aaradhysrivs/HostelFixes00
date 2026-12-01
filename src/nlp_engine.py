"""NLP Root-Cause Discovery engine using sentence embeddings and K-Means."""

import os
import joblib
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer
from sklearn.cluster import KMeans
from sklearn.metrics.pairwise import cosine_similarity

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
DATA_PATH = "data/hostel_grievances.csv"
CLUSTERED_DATA_PATH = "data/clustered_grievances.csv"
NUM_CLUSTERS = 7


def build_root_cause_clusters() -> pd.DataFrame:
    """Embed complaints, cluster into root causes, and save artifacts."""
    df = pd.read_csv(DATA_PATH)

    print("Loading NLP model and generating embeddings...")
    encoder = SentenceTransformer(MODEL_NAME)
    embeddings = encoder.encode(df["complaint_text"].tolist(), show_progress_bar=False)

    print("Clustering complaints into root causes...")
    kmeans = KMeans(n_clusters=NUM_CLUSTERS, random_state=42, n_init=10)
    df["cluster_id"] = kmeans.fit_predict(embeddings)

    # Auto-generate human-readable root-cause labels for each cluster
    cluster_labels = {}
    for cid in range(NUM_CLUSTERS):
        subset = df[df["cluster_id"] == cid]
        top_cat = subset["category"].mode()[0]
        top_block = subset["block"].mode()[0]
        sample_text = subset["complaint_text"].mode()[0]
        cluster_labels[cid] = f"{top_cat} Issue ({top_block}) — e.g., '{sample_text[:45]}...'"

    df["root_cause_label"] = df["cluster_id"].map(cluster_labels)

    # Save artifacts for fast offline inference in Streamlit
    os.makedirs("models", exist_ok=True)
    np.save("models/embeddings.npy", embeddings)
    joblib.dump(kmeans, "models/kmeans_model.joblib")
    joblib.dump(cluster_labels, "models/cluster_labels.joblib")
    df.to_csv(CLUSTERED_DATA_PATH, index=False)

    print(f"Saved {NUM_CLUSTERS} root-cause clusters to {CLUSTERED_DATA_PATH}")
    return df


def find_similar_tickets(new_text: str, encoder: SentenceTransformer, top_k: int = 3) -> float:
    """Return max cosine similarity between a new complaint and historical tickets."""
    hist_embeddings = np.load("models/embeddings.npy")
    new_vec = encoder.encode([new_text])
    sims = cosine_similarity(new_vec, hist_embeddings)[0]
    return float(np.max(sims))


if __name__ == "__main__":
    build_root_cause_clusters()