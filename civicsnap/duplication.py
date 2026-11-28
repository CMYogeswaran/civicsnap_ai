"""
CivicSnap AI - TF-IDF Duplicate Detection Engine (T-05)
Utilizes scikit-learn TfidfVectorizer and cosine similarity to identify
duplicate civic reports within the same category and locality.
"""

from typing import List, Dict, Any, Tuple, Optional
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DUPLICATE_THRESHOLD = 0.75
POSSIBLE_THRESHOLD = 0.50


def classify_similarity(score: float) -> str:
    """
    Classifies a similarity score:
    < 0.50: Low similarity
    0.50 - 0.74: Possible similarity
    >= 0.75: Potential duplicate (warning trigger)
    """
    if score >= DUPLICATE_THRESHOLD:
        return "Potential Duplicate"
    elif score >= POSSIBLE_THRESHOLD:
        return "Possible Similarity"
    else:
        return "Low Similarity"


def check_duplicates(
    category: str,
    area: str,
    description: str,
    active_reports: Optional[List[Dict[str, Any]]] = None,
    threshold: float = DUPLICATE_THRESHOLD
) -> Dict[str, Any]:
    """
    T-05: Compares new report description against active reports in the same
    category and area using TF-IDF vectorization and cosine similarity.
    
    Args:
        category: Selected issue category
        area: Locality / area name
        description: Text description entered by citizen
        active_reports: List of active report dictionaries (filtered by category/area)
        threshold: Duplicate trigger threshold (default: 0.75)
        
    Returns:
        dict containing:
            - is_duplicate (bool): True if max_similarity >= threshold
            - max_similarity (float): Maximum similarity score (0.0 to 1.0)
            - similarity_label (str): Classification label
            - highest_match (dict or None): Best matching report with similarity
            - matches (list): All reports with similarity >= 0.50, sorted descending
    """
    default_result: Dict[str, Any] = {
        "is_duplicate": False,
        "max_similarity": 0.0,
        "similarity_label": "Low Similarity",
        "highest_match": None,
        "matches": []
    }

    # Handle edge case: empty description or no active reports
    if not description or not description.strip():
        return default_result

    if not active_reports:
        return default_result

    # Filter active reports to same category and area for targeted civic duplicate matching
    # If filtered set is empty, fallback to checking reports in the same area or category
    candidate_reports = [
        r for r in active_reports
        if r.get("category", "").strip().lower() == category.strip().lower()
        and r.get("area", "").strip().lower() == area.strip().lower()
    ]

    # If no candidate in exact category + area, check same category across area
    if not candidate_reports:
        candidate_reports = [
            r for r in active_reports
            if r.get("category", "").strip().lower() == category.strip().lower()
        ]

    if not candidate_reports:
        return default_result

    # Prepare corpus for TF-IDF vectorization
    corpus = [r.get("description", "") for r in candidate_reports]
    query_text = description.strip()

    try:
        # Vectorize using word n-grams (1, 2) and english stop words
        vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            token_pattern=r"(?u)\b\w+\b"
        )
        
        # Fit on all descriptions including the query
        all_texts = corpus + [query_text]
        tfidf_matrix = vectorizer.fit_transform(all_texts)
        
        # Candidate vectors: indices 0 to len(corpus)-1; Query vector: last row
        candidate_vectors = tfidf_matrix[:-1]
        query_vector = tfidf_matrix[-1:]
        
        # Calculate cosine similarity matrix (shape: 1 x len(candidate_reports))
        similarity_scores = cosine_similarity(query_vector, candidate_vectors)[0]
    except Exception:
        # Fallback if vocabulary is completely empty or words filtered
        return default_result

    ranked_matches = []
    for idx, sim in enumerate(similarity_scores):
        sim_val = round(float(sim), 4)
        if sim_val >= POSSIBLE_THRESHOLD:
            match_item = dict(candidate_reports[idx])
            match_item["similarity_score"] = sim_val
            match_item["similarity_label"] = classify_similarity(sim_val)
            ranked_matches.append(match_item)

    ranked_matches.sort(key=lambda x: x["similarity_score"], reverse=True)

    max_sim = float(np.max(similarity_scores)) if len(similarity_scores) > 0 else 0.0
    max_sim = round(max_sim, 4)
    is_dup = max_sim >= threshold
    highest_match = ranked_matches[0] if ranked_matches else None

    return {
        "is_duplicate": is_dup,
        "max_similarity": max_sim,
        "similarity_label": classify_similarity(max_sim),
        "highest_match": highest_match,
        "matches": ranked_matches
    }

