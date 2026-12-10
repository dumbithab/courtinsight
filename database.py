"""
database.py
-----------
Everything that touches the SQLite database lives in this file.
The pages (views) never write SQL; they only call the functions below.

Data is stored in data/courtinsight.db, so it is still there after the
application is restarted.
"""

import os
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime

import pandas as pd

# ---------------------------------------------------------------- settings
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "courtinsight.db")
SAMPLE_CSV_PATH = os.path.join(DATA_DIR, "sample_cases.csv")

# Allowed values for the drop-down fields
CASE_TYPES = ["Civil", "Criminal", "Family", "Property", "Commercial",
              "Consumer", "Labour", "Tax", "Constitutional"]
CASE_STATUSES = ["Pending", "Disposed"]
PRIORITIES = ["High", "Medium", "Low"]

# Fields the user fills in (case_id is created automatically by SQLite)
INPUT_FIELDS = ["case_number", "case_title", "court_name", "filing_date",
                "case_type", "case_status", "priority", "description"]
ALL_FIELDS = ["case_id"] + INPUT_FIELDS

# Fields that must not be empty (description is optional)
REQUIRED_FIELDS = {
    "case_number": "Case number",
    "case_title": "Case title",
    "court_name": "Court name",
    "filing_date": "Filing date",
    "case_type": "Case type",
    "case_status": "Case status",
    "priority": "Priority",
}

# SQL text built once from the field list
SELECT_COLUMNS = ", ".join(ALL_FIELDS)
INSERT_SQL = "INSERT INTO cases ({}) VALUES ({})".format(
    ", ".join(INPUT_FIELDS), ", ".join("?" for _ in INPUT_FIELDS))
UPDATE_SQL = "UPDATE cases SET {} WHERE case_id = ?".format(
    ", ".join(f"{field} = ?" for field in INPUT_FIELDS))

# Columns that may be used for "group by" statistics (protects the SQL)
GROUPABLE = {"priority", "case_type", "case_status", "court_name"}


# ------------------------------------------------------------- connection
def get_connection():
    """Open a connection to the SQLite file (creates the folder if needed)."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row  # lets us read columns by name
    return connection


@contextmanager
def db():
    """Open a connection, save (commit) on success, undo (rollback) on error."""
    connection = get_connection()
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_db():
    """Create the cases table if it does not exist yet."""
    with db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS cases (
                case_id     INTEGER PRIMARY KEY AUTOINCREMENT,
                case_number TEXT NOT NULL UNIQUE COLLATE NOCASE,
                case_title  TEXT NOT NULL,
                court_name  TEXT NOT NULL,
                filing_date TEXT NOT NULL,
                case_type   TEXT NOT NULL,
                case_status TEXT NOT NULL,
                priority    TEXT NOT NULL,
                description TEXT DEFAULT ''
            )
            """
        )
        # UNIQUE ... COLLATE NOCASE means "CIV/1" and "civ/1" count as duplicates.


# ------------------------------------------------------------- validation
def _to_text(value):
    """Turn any value (None, NaN, number, text) into clean text."""
    if value is None:
        return ""
    if isinstance(value, float) and pd.isna(value):
        return ""
    return str(value).strip()


def _parse_date(value):
    """Return the date as 'YYYY-MM-DD', or None if it cannot be understood."""
    if isinstance(value, datetime):          # check datetime before date
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    text = _to_text(value)
    for date_format in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, date_format).date().isoformat()
        except ValueError:
            continue
    return None


def _match_choice(value, choices):
    """Match text to an allowed choice, ignoring upper/lower case."""
    for choice in choices:
        if value.lower() == choice.lower():
            return choice
    return None


def clean_case(data):
    """
    Check and tidy one case record.
    Returns (cleaned_record, list_of_error_messages).
    """
    errors = []
    cleaned = {field: _to_text(data.get(field))
               for field in INPUT_FIELDS if field != "filing_date"}

    # 1. required text fields
    for field, label in REQUIRED_FIELDS.items():
        if field != "filing_date" and not cleaned[field]:
            errors.append(f"{label} is required.")

    if len(cleaned["case_number"]) > 50:
        errors.append("Case number must be 50 characters or fewer.")

    # 2. filing date
    iso_date = _parse_date(data.get("filing_date"))
    if iso_date is None:
        errors.append("Filing date is missing or not in YYYY-MM-DD / DD-MM-YYYY format.")
    elif iso_date > date.today().isoformat():
        errors.append("Filing date cannot be in the future.")
    cleaned["filing_date"] = iso_date or ""

    # 3. drop-down fields must be one of the allowed values
    for field, choices, label in (("case_type", CASE_TYPES, "Case type"),
                                  ("case_status", CASE_STATUSES, "Case status"),
                                  ("priority", PRIORITIES, "Priority")):
        if cleaned[field]:
            match = _match_choice(cleaned[field], choices)
            if match is None:
                errors.append(f"{label} must be one of: {', '.join(choices)}.")
            else:
                cleaned[field] = match
    return cleaned, errors


def _values(cleaned):
    """Record values in the same order as INPUT_FIELDS."""
    return tuple(cleaned[field] for field in INPUT_FIELDS)


# -------------------------------------------------------- add / edit / delete
def add_case(data):
    """Add one case. Returns (True/False, message)."""
    cleaned, errors = clean_case(data)
    if errors:
        return False, " ".join(errors)
    try:
        with db() as conn:
            cursor = conn.execute(INSERT_SQL, _values(cleaned))
            new_id = cursor.lastrowid
        return True, f"Case {cleaned['case_number']} was added (Case ID {new_id})."
    except sqlite3.IntegrityError:
        return False, (f"Case number '{cleaned['case_number']}' already exists. "
                       "Each case number must be unique.")
    except sqlite3.Error as error:
        return False, f"Database error: {error}"


def update_case(case_id, data):
    """Update an existing case. Returns (True/False, message)."""
    cleaned, errors = clean_case(data)
    if errors:
        return False, " ".join(errors)
    try:
        with db() as conn:
            cursor = conn.execute(UPDATE_SQL, _values(cleaned) + (int(case_id),))
            if cursor.rowcount == 0:
                return False, "That case no longer exists."
        return True, f"Case {cleaned['case_number']} was updated."
    except sqlite3.IntegrityError:
        return False, (f"Case number '{cleaned['case_number']}' is already used "
                       "by another case.")
    except sqlite3.Error as error:
        return False, f"Database error: {error}"


def delete_case(case_id):
    """Delete a case by its Case ID. Returns (True/False, message)."""
    try:
        with db() as conn:
            cursor = conn.execute("DELETE FROM cases WHERE case_id = ?", (int(case_id),))
            if cursor.rowcount == 0:
                return False, "That case no longer exists."
        return True, "The case was deleted."
    except sqlite3.Error as error:
        return False, f"Database error: {error}"


# ------------------------------------------------------------- CSV import
def import_dataframe(df):
    """
    Import many cases from a pandas DataFrame (for example a CSV file).
    Invalid rows and duplicate case numbers are skipped, never imported.
    Returns a dictionary with the counts and messages.
    """
    result = {"added": 0, "duplicates": 0, "invalid": 0, "messages": [], "fatal": ""}

    df = df.copy()
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    missing = [field for field in REQUIRED_FIELDS if field not in df.columns]
    if missing:
        result["fatal"] = "The CSV is missing these column(s): " + ", ".join(missing)
        return result

    try:
        with db() as conn:                       # one transaction = fast and safe
            for position, row in enumerate(df.to_dict("records")):
                line = position + 2              # +1 for header, +1 because humans count from 1
                cleaned, errors = clean_case(row)
                if errors:
                    result["invalid"] += 1
                    result["messages"].append(f"Row {line}: {' '.join(errors)}")
                    continue
                try:
                    conn.execute(INSERT_SQL, _values(cleaned))
                    result["added"] += 1
                except sqlite3.IntegrityError:
                    result["duplicates"] += 1
                    result["messages"].append(
                        f"Row {line}: case number '{cleaned['case_number']}' "
                        "already exists, skipped.")
    except sqlite3.Error as error:
        result["added"] = 0                      # the whole transaction was rolled back
        result["fatal"] = f"Database error: {error}"
    return result


# ------------------------------------------------------------- reading data
def get_all_cases():
    """All cases as a pandas DataFrame (oldest Case ID first)."""
    with db() as conn:
        return pd.read_sql_query(
            f"SELECT {SELECT_COLUMNS} FROM cases ORDER BY case_id", conn)


def get_case(case_id):
    """One case as a dictionary, or None if it does not exist."""
    with db() as conn:
        row = conn.execute(
            f"SELECT {SELECT_COLUMNS} FROM cases WHERE case_id = ?",
            (int(case_id),)).fetchone()
    return dict(row) if row else None


def get_recent_cases(limit=10):
    """The most recently filed cases."""
    with db() as conn:
        return pd.read_sql_query(
            f"SELECT {SELECT_COLUMNS} FROM cases "
            "ORDER BY filing_date DESC, case_id DESC LIMIT ?",
            conn, params=(int(limit),))


# --------------------------------------------------------- dashboard numbers
def get_summary():
    """Headline numbers for the dashboard cards."""
    with db() as conn:
        row = conn.execute(
            """
            SELECT COUNT(*) AS total,
                   COALESCE(SUM(case_status = 'Pending'), 0)  AS pending,
                   COALESCE(SUM(case_status = 'Disposed'), 0) AS disposed,
                   COALESCE(SUM(case_status = 'Pending' AND priority = 'High'), 0) AS high_pending,
                   AVG(CASE WHEN case_status = 'Pending'
                            THEN julianday('now') - julianday(filing_date) END) AS avg_age
            FROM cases
            """).fetchone()
    avg_age = row["avg_age"]
    return {
        "total": row["total"],
        "pending": row["pending"],
        "disposed": row["disposed"],
        "high_pending": row["high_pending"],
        "avg_pending_age_days": round(avg_age) if avg_age is not None else None,
    }


def count_by(column, limit=None):
    """Number of cases per value of a column, e.g. per priority or per type."""
    if column not in GROUPABLE:
        raise ValueError(f"Cannot group by '{column}'.")
    sql = f"SELECT {column}, COUNT(*) AS cases FROM cases GROUP BY {column} ORDER BY cases DESC"
    params = ()
    if limit:
        sql += " LIMIT ?"
        params = (int(limit),)
    with db() as conn:
        return pd.read_sql_query(sql, conn, params=params)


def count_by_year_and_status():
    """Cases filed per year, split into Pending and Disposed."""
    with db() as conn:
        return pd.read_sql_query(
            """
            SELECT strftime('%Y', filing_date) AS year, case_status, COUNT(*) AS cases
            FROM cases GROUP BY year, case_status ORDER BY year
            """, conn)
