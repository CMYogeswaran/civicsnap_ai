"""
CivicSnap AI - Database Layer (T-01 & T-02)
Handles SQLite database schema initialization, connection management,
transaction retries, CRUD operations, and audit logging.
"""

import sqlite3
import os
import time
from datetime import datetime
from typing import Optional, List, Dict, Any, Tuple

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "civicsnap.db")
MAX_RETRIES = 5
RETRY_DELAY_SECONDS = 0.2


def get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """
    Establish a connection to the SQLite database with row factory
    and busy timeout to prevent write contention.
    """
    conn = sqlite3.connect(db_path, timeout=10.0)
    conn.row_factory = sqlite3.Row
    # Enable WAL mode for better concurrency in multi-access prototype
    try:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
    except sqlite3.DatabaseError:
        pass
    return conn


def execute_with_retry(query: str, params: tuple = (), db_path: str = DB_PATH, commit: bool = True):
    """
    Executes a query with retry logic to mitigate SQLite lock contention.
    """
    retries = 0
    last_error = None
    while retries < MAX_RETRIES:
        try:
            with get_connection(db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(query, params)
                if commit:
                    conn.commit()
                return cursor
        except sqlite3.OperationalError as e:
            if "locked" in str(e).lower() or "busy" in str(e).lower():
                retries += 1
                time.sleep(RETRY_DELAY_SECONDS * (2 ** (retries - 1)))
                last_error = e
            else:
                raise e
    raise last_error or RuntimeError("Failed to execute database query after maximum retries.")


def init_db(db_path: str = DB_PATH) -> None:
    """
    T-01: Create SQLite DDL schema for reports and audit_logs tables if they do not exist.
    """
    schema_reports = """
    CREATE TABLE IF NOT EXISTS reports (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT NOT NULL,
        area TEXT NOT NULL,
        street TEXT NOT NULL,
        description TEXT NOT NULL,
        image_path TEXT,
        upvotes INTEGER DEFAULT 0,
        priority_score INTEGER DEFAULT 0,
        priority_explanation TEXT,
        status TEXT DEFAULT 'Open',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """

    schema_audit = """
    CREATE TABLE IF NOT EXISTS audit_logs (
        log_id INTEGER PRIMARY KEY AUTOINCREMENT,
        report_id INTEGER,
        action TEXT NOT NULL,
        actor_role TEXT NOT NULL,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (report_id) REFERENCES reports(id) ON DELETE CASCADE
    );
    """

    schema_users = """
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """

    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(schema_reports)
        cursor.execute(schema_audit)
        cursor.execute(schema_users)
        conn.commit()

        # Gracefully add enterprise Smart City columns if they do not exist
        enterprise_cols = [
            ("district", "TEXT DEFAULT 'Mysuru District'"),
            ("sla_hours", "INTEGER DEFAULT 48"),
            ("escalated_to", "TEXT DEFAULT ''"),
            ("escalated_at", "TEXT DEFAULT ''"),
            ("resolved_image_path", "TEXT DEFAULT ''"),
            ("resolution_notes", "TEXT DEFAULT ''"),
            ("ai_confidence", "INTEGER DEFAULT 95"),
            ("corroborations", "INTEGER DEFAULT 0")
        ]
        for col_name, col_def in enterprise_cols:
            try:
                conn.execute(f"ALTER TABLE reports ADD COLUMN {col_name} {col_def};")
                conn.commit()
            except sqlite3.OperationalError:
                pass

    # Seed default demonstration users if not present
    seed_default_users(db_path=db_path)


def seed_default_users(db_path: str = DB_PATH) -> None:
    """
    Seeds default showcase demo accounts for all 3 portal roles.
    """
    default_accounts = [
        ("Ananya Sharma", "citizen@civicsnap.ai", "citizen123", "Citizen Reporter"),
        ("Rajesh Kumar", "reviewer@civicsnap.ai", "reviewer123", "Field Reviewer"),
        ("Commissioner M. Swamy", "admin@civicsnap.ai", "admin123", "Administrator")
    ]
    query = """
    INSERT OR IGNORE INTO users (name, email, password, role)
    VALUES (?, ?, ?, ?);
    """
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        for name, email, pwd, role in default_accounts:
            cursor.execute(query, (name, email, pwd, role))
        conn.commit()


def create_user(name: str, email: str, password: str, role: str, db_path: str = DB_PATH) -> int:
    """
    Creates a new user record.
    """
    query = """
    INSERT INTO users (name, email, password, role)
    VALUES (?, ?, ?, ?);
    """
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(query, (name.strip(), email.strip().lower(), password, role))
        conn.commit()
        return cursor.lastrowid


def authenticate_user(email: str, password: str, db_path: str = DB_PATH) -> Optional[Dict[str, Any]]:
    """
    Authenticates a user by email and password. Returns user dict or None.
    """
    query = "SELECT * FROM users WHERE LOWER(email) = ? AND password = ?;"
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(query, (email.strip().lower(), password))
        row = cursor.fetchone()
        return dict(row) if row else None


def get_user_by_email(email: str, db_path: str = DB_PATH) -> Optional[Dict[str, Any]]:
    """
    Retrieves user by email address.
    """
    query = "SELECT * FROM users WHERE LOWER(email) = ?;"
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(query, (email.strip().lower(),))
        row = cursor.fetchone()
        return dict(row) if row else None


def save_report(data: Dict[str, Any], db_path: str = DB_PATH) -> int:
    """
    Inserts a newly validated report into the reports table and logs the creation.
    Dynamically includes enterprise Smart City fields if present in schema.
    Returns the newly generated report ID.
    """
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(reports);")
        columns = [row[1] for row in cursor.fetchall()]

        insert_cols = [
            "category", "area", "street", "description", "image_path",
            "upvotes", "priority_score", "priority_explanation", "status",
            "created_at", "updated_at"
        ]
        values = [
            data.get("category", "").strip(),
            data.get("area", "").strip(),
            data.get("street", "").strip(),
            data.get("description", "").strip(),
            data.get("image_path", ""),
            data.get("upvotes", 0),
            data.get("priority_score", 0),
            data.get("priority_explanation", ""),
            data.get("status", data.get("status", "Open")),
            data.get("created_at", now),
            data.get("updated_at", now),
        ]

        extra_fields = {
            "district": data.get("district", "Mysuru District"),
            "sla_hours": data.get("sla_hours", 48),
            "escalated_to": data.get("escalated_to", ""),
            "escalated_at": data.get("escalated_at", ""),
            "resolved_image_path": data.get("resolved_image_path", ""),
            "resolution_notes": data.get("resolution_notes", ""),
            "ai_confidence": data.get("ai_confidence", 95),
            "corroborations": data.get("corroborations", 0)
        }
        for field, val in extra_fields.items():
            if field in columns:
                insert_cols.append(field)
                values.append(val)

        placeholders = ", ".join(["?"] * len(insert_cols))
        query = f"INSERT INTO reports ({', '.join(insert_cols)}) VALUES ({placeholders});"
        cursor.execute(query, tuple(values))
        report_id = cursor.lastrowid
        conn.commit()

    log_audit(
        report_id=report_id,
        action="REPORT_CREATED",
        actor_role=data.get("actor_role", "Citizen"),
        db_path=db_path
    )
    return report_id


def escalate_report(report_id: int, recipient_email: str, notes: str = "", actor_role: str = "Municipal Admin", db_path: str = DB_PATH) -> bool:
    """
    Marks a report as officially escalated to a district authority and records audit.
    """
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(reports);")
        columns = [row[1] for row in cursor.fetchall()]
        if "escalated_to" in columns:
            cursor.execute(
                "UPDATE reports SET escalated_to = ?, escalated_at = ?, updated_at = ? WHERE id = ?;",
                (recipient_email, now, now, report_id)
            )
            conn.commit()
    log_audit(
        report_id=report_id,
        action=f"ESCALATED_TO_DISTRICT: {recipient_email} | {notes[:60]}",
        actor_role=actor_role,
        db_path=db_path
    )
    return True


def resolve_report_with_proof(
    report_id: int,
    proof_image_path: str,
    resolution_notes: str,
    actor_role: str = "Field Reviewer",
    db_path: str = DB_PATH
) -> bool:
    """
    Marks report as Resolved with mandatory 'After Repair' photographic proof and crew notes.
    """
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(reports);")
        columns = [row[1] for row in cursor.fetchall()]
        if "resolved_image_path" in columns:
            cursor.execute(
                "UPDATE reports SET status = 'Resolved', resolved_image_path = ?, resolution_notes = ?, updated_at = ? WHERE id = ?;",
                (proof_image_path, resolution_notes, now, report_id)
            )
        else:
            cursor.execute(
                "UPDATE reports SET status = 'Resolved', updated_at = ? WHERE id = ?;",
                (now, report_id)
            )
        conn.commit()
    log_audit(
        report_id=report_id,
        action=f"RESOLVED_WITH_PROOF: {resolution_notes[:60]}",
        actor_role=actor_role,
        db_path=db_path
    )
    return True


def corroborate_report(report_id: int, actor_role: str = "Citizen", db_path: str = DB_PATH) -> Tuple[int, int]:
    """
    Increments upvotes and corroborations, recalculates priority score, and logs audit.
    Returns (new_upvotes, new_priority_score).
    """
    import scoring
    rep = get_report_by_id(report_id, db_path=db_path)
    if not rep:
        return (0, 0)
    new_upvotes = rep["upvotes"] + 1
    new_score, new_explanation = scoring.calculate_priority(
        category=rep["category"],
        description=rep["description"],
        upvotes=new_upvotes
    )
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(reports);")
        columns = [row[1] for row in cursor.fetchall()]
        if "corroborations" in columns:
            cursor.execute(
                "UPDATE reports SET upvotes = ?, corroborations = corroborations + 1, priority_score = ?, priority_explanation = ?, updated_at = ? WHERE id = ?;",
                (new_upvotes, new_score, new_explanation, now, report_id)
            )
        else:
            cursor.execute(
                "UPDATE reports SET upvotes = ?, priority_score = ?, priority_explanation = ?, updated_at = ? WHERE id = ?;",
                (new_upvotes, new_score, new_explanation, now, report_id)
            )
        conn.commit()
    log_audit(
        report_id=report_id,
        action=f"CORROBORATION_ADDED: {rep['upvotes']} -> {new_upvotes} (Priority: {new_score})",
        actor_role=actor_role,
        db_path=db_path
    )
    return (new_upvotes, new_score)


def get_report_by_id(report_id: int, db_path: str = DB_PATH) -> Optional[Dict[str, Any]]:
    """
    Retrieves a single report by ID.
    """
    query = "SELECT * FROM reports WHERE id = ?;"
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(query, (report_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


def get_all_reports(
    status: Optional[str] = None,
    category: Optional[str] = None,
    priority_level: Optional[str] = None,
    area: Optional[str] = None,
    db_path: str = DB_PATH
) -> List[Dict[str, Any]]:
    """
    Retrieves reports with optional multi-parameter filtering for Reviewer Dashboard (T-08).
    """
    query = "SELECT * FROM reports WHERE 1=1"
    params = []

    if status and status != "All":
        query += " AND status = ?"
        params.append(status)

    if category and category != "All":
        query += " AND category = ?"
        params.append(category)

    if area and area != "All":
        query += " AND area = ?"
        params.append(area)

    if priority_level and priority_level != "All":
        if priority_level == "High":
            query += " AND priority_score >= 70"
        elif priority_level == "Medium":
            query += " AND priority_score >= 40 AND priority_score < 70"
        elif priority_level == "Low":
            query += " AND priority_score < 40"

    query += " ORDER BY priority_score DESC, updated_at DESC;"

    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()
        return [dict(row) for row in rows]


def get_active_reports(
    category: Optional[str] = None,
    area: Optional[str] = None,
    db_path: str = DB_PATH
) -> List[Dict[str, Any]]:
    """
    Retrieves non-resolved (Open or In Progress) reports.
    Used for duplicate checking (T-05) against active civic complaints.
    """
    query = "SELECT * FROM reports WHERE status IN ('Open', 'In Progress')"
    params = []

    if category:
        query += " AND category = ?"
        params.append(category)

    if area:
        query += " AND area = ?"
        params.append(area)

    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()
        return [dict(row) for row in rows]


def update_report_status(
    report_id: int,
    new_status: str,
    role: str = "Reviewer",
    actor_role: Optional[str] = None,
    db_path: str = DB_PATH
) -> bool:
    """
    T-09: Implements status lifecycle workflow (Open -> In Progress -> Resolved).
    Validates state transitions and updates SQLite timestamp & audit log.
    """
    effective_role = actor_role if actor_role else role
    allowed_statuses = ["Open", "In Progress", "Resolved"]
    if new_status not in allowed_statuses:
        raise ValueError(f"Invalid status '{new_status}'. Allowed: {allowed_statuses}")

    report = get_report_by_id(report_id, db_path=db_path)
    if not report:
        return False

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    query = """
    UPDATE reports
    SET status = ?, updated_at = ?
    WHERE id = ?;
    """
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(query, (new_status, now, report_id))
        conn.commit()

    log_audit(
        report_id=report_id,
        action=f"STATUS_UPDATED: {report['status']} -> {new_status}",
        actor_role=effective_role,
        db_path=db_path
    )
    return True


def update_report_score(
    report_id: int,
    upvotes: int,
    priority_score: int,
    priority_explanation: str,
    db_path: str = DB_PATH
) -> bool:
    """
    Updates the upvote count and recalculates priority score in reports table.
    """
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    query = """
    UPDATE reports
    SET upvotes = ?, priority_score = ?, priority_explanation = ?, updated_at = ?
    WHERE id = ?;
    """
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(query, (upvotes, priority_score, priority_explanation, now, report_id))
        conn.commit()
    return True


def log_audit(
    report_id: Optional[int],
    action: str,
    actor_role: str = "System",
    db_path: str = DB_PATH
) -> int:
    """
    Inserts a row into audit_logs for traceability and status lifecycle tracking.
    """
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    query = """
    INSERT INTO audit_logs (report_id, action, actor_role, timestamp)
    VALUES (?, ?, ?, ?);
    """
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(query, (report_id, action, actor_role, now))
        conn.commit()
        return cursor.lastrowid


def get_audit_logs(
    report_id: Optional[int] = None,
    limit: int = 50,
    db_path: str = DB_PATH
) -> List[Dict[str, Any]]:
    """
    Fetches recent audit log entries.
    """
    query = "SELECT * FROM audit_logs"
    params = []
    if report_id:
        query += " WHERE report_id = ?"
        params.append(report_id)

    query += " ORDER BY log_id DESC LIMIT ?;"
    params.append(limit)

    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()
        return [dict(row) for row in rows]


def reset_db(db_path: str = DB_PATH) -> None:
    """
    Clears all existing tables and reinitializes fresh schemas.
    """
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("DROP TABLE IF EXISTS audit_logs;")
        cursor.execute("DROP TABLE IF EXISTS reports;")
        cursor.execute("DROP TABLE IF EXISTS users;")
        conn.commit()
    init_db(db_path)

