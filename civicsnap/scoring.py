"""
CivicSnap AI - Deterministic Priority Scoring Engine (T-07)
Calculates deterministic rule-based priority scores (0-100) and plain-language
explanations using category severity, hazard keywords, and upvotes.
"""

from typing import Tuple, List, Dict, Any

# Category Severity Weights as defined in PRISM-P & PRISM-S
CATEGORY_WEIGHTS: Dict[str, int] = {
    "Open Manhole": 40,
    "Blocked Drainage": 30,
    "Road Pothole": 25,
    "Broken Streetlight": 20,
    "Overflowing Garbage Bin": 15,
    "Overflowing Garbage": 15,  # Alias
}

# Hazard Keywords with their respective priority point bonuses
HAZARD_KEYWORDS: Dict[str, int] = {
    "Open Manhole": 25,
    "Accident Risk": 25,
    "Blocking Traffic": 20,
    "Main Road": 15,
    "Waterlogging": 15,
    "Deep Pothole": 15,
    "Overflowing": 10,
}

# Upvote Count Thresholds to bonus score mapping
def get_upvote_bonus(upvotes: int) -> int:
    """
    Returns bonus priority points based on community upvote count:
    1-2 upvotes: +5
    3-5 upvotes: +10
    6-10 upvotes: +15
    >10 upvotes: +20
    """
    if upvotes <= 0:
        return 0
    elif 1 <= upvotes <= 2:
        return 5
    elif 3 <= upvotes <= 5:
        return 10
    elif 6 <= upvotes <= 10:
        return 15
    else:
        return 20


def get_priority_level(score: int) -> str:
    """
    Classifies a priority score (0-100) into High, Medium, or Low:
    High: 70 - 100
    Medium: 40 - 69
    Low: 0 - 39
    """
    if score >= 70:
        return "High"
    elif score >= 40:
        return "Medium"
    else:
        return "Low"


def calculate_priority(
    category: str,
    description: str,
    upvotes: int = 0
) -> Tuple[int, str]:
    """
    Calculates a deterministic rule-based score (0-100) and produces
    a clear plain-language explanation string.
    
    Returns:
        (priority_score, explanation_string)
    """
    category_clean = category.strip()
    category_score = CATEGORY_WEIGHTS.get(category_clean, 10)
    
    detected_keywords: List[Tuple[str, int]] = []
    text_lower = (description or "").lower()
    
    # Check for hazard keywords (case-insensitive)
    for kw, bonus in HAZARD_KEYWORDS.items():
        # Avoid redundant addition if category itself is "Open Manhole" and keyword is "Open Manhole"
        # unless description explicitly mentions it
        if kw.lower() in text_lower:
            detected_keywords.append((kw, bonus))
            
    hazard_score = sum(bonus for _, bonus in detected_keywords)
    upvote_bonus = get_upvote_bonus(upvotes)
    
    raw_score = category_score + hazard_score + upvote_bonus
    # Score is bounded strictly between 0 and 100
    final_score = min(100, max(0, raw_score))
    
    priority_level = get_priority_level(final_score)
    
    # Build plain-language explanation badge
    parts = [f"[{priority_level} Priority - {final_score}/100]"]
    parts.append(f"Category Base: {category_clean} (+{category_score} pts)")
    
    if detected_keywords:
        kw_details = ", ".join([f"'{k}' (+{b} pts)" for k, b in detected_keywords])
        parts.append(f"Hazard Keywords: {kw_details}")
    else:
        parts.append("Hazard Keywords: None detected")
        
    if upvotes > 0:
        parts.append(f"Community Upvotes: {upvotes} (+{upvote_bonus} pts)")
    else:
        parts.append("Community Upvotes: 0 (+0 pts)")
        
    explanation = " | ".join(parts)
    return final_score, explanation


def get_badge_ui_props(score: int) -> Dict[str, str]:
    """
    Returns presentation attributes for Streamlit UI rendering.
    """
    level = get_priority_level(score)
    if level == "High":
        return {
            "level": "High",
            "color": "#EF4444",
            "bg": "#FEE2E2",
            "icon": "🔴"
        }
    elif level == "Medium":
        return {
            "level": "Medium",
            "color": "#F59E0B",
            "bg": "#FEF3C7",
            "icon": "🟡"
        }
    else:
        return {
            "level": "Low",
            "color": "#10B981",
            "bg": "#D1FAE5",
            "icon": "🟢"
        }

