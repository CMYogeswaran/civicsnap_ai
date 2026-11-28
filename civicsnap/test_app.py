"""
CivicSnap AI - Comprehensive Test Suite (T-13)
Unit and Integration tests for Database Layer, Priority Scoring,
TF-IDF Duplicate Detection, and Status Lifecycle Workflows.
"""

import os
import pytest
import tempfile
import database
import scoring
import duplication


@pytest.fixture
def temp_db():
    """
    Creates an isolated temporary SQLite database for test execution.
    """
    import gc
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    database.init_db(path)
    yield path
    gc.collect()
    try:
        if os.path.exists(path):
            os.remove(path)
        for ext in ["-wal", "-shm"]:
            if os.path.exists(path + ext):
                os.remove(path + ext)
    except (PermissionError, OSError):
        pass


# ============================================================================
# 1. Database & Persistence Layer Tests (T-01, T-02, T-09)
# ============================================================================

def test_db_initialization(temp_db):
    """T-01: Verifies schema creates reports and audit_logs tables."""
    with database.get_connection(temp_db) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [row[0] for row in cursor.fetchall()]
        assert "reports" in tables
        assert "audit_logs" in tables


def test_save_and_retrieve_report(temp_db):
    """T-02: Verifies inserting a report and fetching it by ID."""
    report_data = {
        "category": "Road Pothole",
        "area": "Gokulam",
        "street": "Kalidasa Road",
        "description": "Large pothole causing vehicle damage",
        "image_path": "/fake/path/img.jpg",
        "upvotes": 0,
        "priority_score": 45,
        "priority_explanation": "[Medium Priority - 45/100]",
        "status": "Open",
        "actor_role": "Citizen"
    }
    report_id = database.save_report(report_data, db_path=temp_db)
    assert report_id > 0

    fetched = database.get_report_by_id(report_id, db_path=temp_db)
    assert fetched is not None
    assert fetched["id"] == report_id
    assert fetched["category"] == "Road Pothole"
    assert fetched["area"] == "Gokulam"
    assert fetched["status"] == "Open"
    assert fetched["priority_score"] == 45


def test_status_lifecycle_and_audit_logging(temp_db):
    """T-09: Verifies Open -> In Progress -> Resolved status lifecycle."""
    report_id = database.save_report({
        "category": "Blocked Drainage",
        "area": "Hebbal",
        "street": "Ring Road",
        "description": "Clogged storm drain",
        "status": "Open"
    }, db_path=temp_db)

    # Transition 1: Open -> In Progress
    success = database.update_report_status(report_id, "In Progress", role="Reviewer", db_path=temp_db)
    assert success is True
    report = database.get_report_by_id(report_id, db_path=temp_db)
    assert report["status"] == "In Progress"

    # Transition 2: In Progress -> Resolved
    success = database.update_report_status(report_id, "Resolved", role="Reviewer", db_path=temp_db)
    assert success is True
    report = database.get_report_by_id(report_id, db_path=temp_db)
    assert report["status"] == "Resolved"

    # Check audit logs
    logs = database.get_audit_logs(report_id=report_id, db_path=temp_db)
    assert len(logs) >= 3  # CREATED, STATUS_UPDATED x2
    actions = [l["action"] for l in logs]
    assert any("Open -> In Progress" in a for a in actions)
    assert any("In Progress -> Resolved" in a for a in actions)


def test_invalid_status_transition_rejected(temp_db):
    """T-09: Verifies invalid status strings raise ValueError."""
    report_id = database.save_report({
        "category": "Road Pothole",
        "area": "Gokulam",
        "street": "1st Main",
        "description": "Small bump",
        "status": "Open"
    }, db_path=temp_db)

    with pytest.raises(ValueError):
        database.update_report_status(report_id, "ArchivedUnknown", db_path=temp_db)


def test_get_all_reports_filtering(temp_db):
    """T-08: Verifies multi-parameter filtering for Reviewer Dashboard."""
    database.save_report({
        "category": "Road Pothole", "area": "Gokulam", "street": "S1",
        "description": "Pothole 1", "priority_score": 85, "status": "Open"
    }, db_path=temp_db)
    database.save_report({
        "category": "Open Manhole", "area": "Kuvempunagar", "street": "S2",
        "description": "Manhole 1", "priority_score": 75, "status": "In Progress"
    }, db_path=temp_db)
    database.save_report({
        "category": "Broken Streetlight", "area": "Gokulam", "street": "S3",
        "description": "Light 1", "priority_score": 25, "status": "Resolved"
    }, db_path=temp_db)

    # Filter by category
    potholes = database.get_all_reports(category="Road Pothole", db_path=temp_db)
    assert len(potholes) == 1
    assert potholes[0]["category"] == "Road Pothole"

    # Filter by priority level High (>= 70)
    high_reports = database.get_all_reports(priority_level="High", db_path=temp_db)
    assert len(high_reports) == 2

    # Filter by priority level Low (< 40)
    low_reports = database.get_all_reports(priority_level="Low", db_path=temp_db)
    assert len(low_reports) == 1
    assert low_reports[0]["category"] == "Broken Streetlight"

    # Filter by area
    gokulam_reports = database.get_all_reports(area="Gokulam", db_path=temp_db)
    assert len(gokulam_reports) == 2


# ============================================================================
# 2. Priority Scoring Engine Tests (T-07)
# ============================================================================

def test_priority_category_base_scores():
    """T-07: Verifies category base severity weights."""
    score_manhole, _ = scoring.calculate_priority("Open Manhole", "Clean description without keywords")
    assert score_manhole == 40

    score_drain, _ = scoring.calculate_priority("Blocked Drainage", "Clean description")
    assert score_drain == 30

    score_pothole, _ = scoring.calculate_priority("Road Pothole", "Clean description")
    assert score_pothole == 25

    score_light, _ = scoring.calculate_priority("Broken Streetlight", "Clean description")
    assert score_light == 20

    score_garbage, _ = scoring.calculate_priority("Overflowing Garbage Bin", "Clean description")
    assert score_garbage == 15


def test_priority_hazard_keywords():
    """T-07: Verifies hazard keyword score additions."""
    desc = "Accident risk on main road with deep pothole blocking traffic"
    # Base: 25 (Road Pothole)
    # Hazard: Accident Risk (+25), Main Road (+15), Deep Pothole (+15), Blocking Traffic (+20)
    # Total = 25 + 25 + 15 + 15 + 20 = 100
    score, explanation = scoring.calculate_priority("Road Pothole", desc)
    assert score == 100
    assert "[High Priority - 100/100]" in explanation
    assert "'Accident Risk' (+25 pts)" in explanation
    assert "'Blocking Traffic' (+20 pts)" in explanation


def test_priority_upvotes_and_capping():
    """T-07 & T-11: Verifies upvote additions and ceiling at 100."""
    # Base: 20 (Broken Streetlight)
    # 0 upvotes -> 20
    score_0, _ = scoring.calculate_priority("Broken Streetlight", "Dark street", upvotes=0)
    assert score_0 == 20

    # 2 upvotes -> +5 => 25
    score_2, _ = scoring.calculate_priority("Broken Streetlight", "Dark street", upvotes=2)
    assert score_2 == 25

    # 4 upvotes -> +10 => 30
    score_4, _ = scoring.calculate_priority("Broken Streetlight", "Dark street", upvotes=4)
    assert score_4 == 30

    # 8 upvotes -> +15 => 35
    score_8, _ = scoring.calculate_priority("Broken Streetlight", "Dark street", upvotes=8)
    assert score_8 == 35

    # 15 upvotes -> +20 => 40
    score_15, _ = scoring.calculate_priority("Broken Streetlight", "Dark street", upvotes=15)
    assert score_15 == 40

    # Test ceiling at 100
    score_capped, _ = scoring.calculate_priority(
        "Open Manhole",
        "Open manhole accident risk blocking traffic main road waterlogging deep pothole overflowing",
        upvotes=25
    )
    assert score_capped == 100


def test_priority_explanation_format():
    """T-07: Verifies plain-language explanation includes all details."""
    score, explanation = scoring.calculate_priority("Blocked Drainage", "Severe waterlogging near bus stand", upvotes=3)
    assert "Blocked Drainage" in explanation
    assert "'Waterlogging' (+15 pts)" in explanation
    assert "Community Upvotes: 3 (+10 pts)" in explanation


# ============================================================================
# 3. TF-IDF Duplicate Detection Tests (T-05)
# ============================================================================

def test_duplicate_empty_corpus():
    """T-05: Returns 0.0 similarity and no duplicate when active reports list is empty."""
    res = duplication.check_duplicates("Road Pothole", "Gokulam", "Big pothole on 4th cross", active_reports=[])
    assert res["is_duplicate"] is False
    assert res["max_similarity"] == 0.0
    assert len(res["matches"]) == 0


def test_duplicate_exact_match():
    """T-05: Verifies exact or near-identical text triggers similarity >= 0.75."""
    active = [{
        "id": 101,
        "category": "Road Pothole",
        "area": "Gokulam",
        "street": "Temple Road",
        "description": "Massive deep pothole blocking traffic on the main temple road"
    }]

    new_desc = "Massive deep pothole blocking traffic on the main temple road"
    res = duplication.check_duplicates("Road Pothole", "Gokulam", new_desc, active_reports=active)
    assert res["is_duplicate"] is True
    assert res["max_similarity"] >= 0.75
    assert res["similarity_label"] == "Potential Duplicate"
    assert res["highest_match"]["id"] == 101


def test_duplicate_distinct_issue():
    """T-05: Verifies distinct descriptions in same area do not falsely trigger duplicate."""
    active = [{
        "id": 102,
        "category": "Broken Streetlight",
        "area": "VV Mohalla",
        "street": "Kalidasa Road",
        "description": "Streetlight fixture completely broken and hanging dangerously"
    }]

    new_desc = "Underground water pipe leaking on sidewalk causing small puddle"
    res = duplication.check_duplicates("Broken Streetlight", "VV Mohalla", new_desc, active_reports=active)
    assert res["is_duplicate"] is False
    assert res["max_similarity"] < 0.50
    assert res["similarity_label"] == "Low Similarity"


# ============================================================================
# 4. Upvoting & Priority Recalculation Integration (T-11)
# ============================================================================

def test_upvoting_recalculates_priority(temp_db):
    """T-11: Verifies citizen upvote increments count and recalculates score."""
    score_initial, expl_initial = scoring.calculate_priority("Road Pothole", "Pothole on street", upvotes=0)
    report_id = database.save_report({
        "category": "Road Pothole",
        "area": "Gokulam",
        "street": "2nd Cross",
        "description": "Pothole on street",
        "upvotes": 0,
        "priority_score": score_initial,
        "priority_explanation": expl_initial,
        "status": "Open"
    }, db_path=temp_db)

    # Perform upvote
    report = database.get_report_by_id(report_id, db_path=temp_db)
    new_upvotes = report["upvotes"] + 1
    new_score, new_expl = scoring.calculate_priority(
        category=report["category"],
        description=report["description"],
        upvotes=new_upvotes
    )
    database.update_report_score(report_id, new_upvotes, new_score, new_expl, db_path=temp_db)
    database.log_audit(report_id, f"UPVOTE_ADDED: {new_upvotes}", actor_role="Citizen", db_path=temp_db)

    updated = database.get_report_by_id(report_id, db_path=temp_db)
    assert updated["upvotes"] == 1
    assert updated["priority_score"] == score_initial + 5  # 1 upvote gives +5
    assert "Community Upvotes: 1 (+5 pts)" in updated["priority_explanation"]
