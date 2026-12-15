
import sqlite3
import pandas as pd
import re
from datetime import datetime, timezone

import os
import sqlite3
import pandas as pd
import re
from datetime import datetime, timezone

DB_PATH = os.path.join(
    os.getcwd(),
    "leads.db"
)
INDUSTRIES = {
    "Solar": [
        "solar", "renewable energy", "photovoltaic",
        "solar panel", "solar power"
    ],
    "Education": [
        "school", "college", "university", "education",
        "institute", "academy"
    ],
    "Real Estate": [
        "real estate", "builder", "construction",
        "property", "developer", "housing"
    ],
    "Banking Societies": [
        "bank", "cooperative", "credit society",
        "finance", "financial institution", "nbfc"
    ]
}


def normalize(value):
    if pd.isna(value):
        return ""
    return re.sub(r"\s+", " ", str(value)).strip()


def classify_industry(row):
    text = " ".join([
        normalize(row.get("company", "")),
        normalize(row.get("industry", "")),
        normalize(row.get("description", ""))
    ]).lower()

    for industry, keywords in INDUSTRIES.items():
        if any(keyword in text for keyword in keywords):
            return industry

    return "Other"


def score_lead(row):
    score = 0

    if normalize(row.get("company")):
        score += 15

    if normalize(row.get("website")):
        score += 15

    if normalize(row.get("email")):
        score += 20

    if normalize(row.get("phone")):
        score += 15

    if normalize(row.get("contact_person")):
        score += 15

    if normalize(row.get("location")):
        score += 10

    if normalize(row.get("description")):
        score += 10

    return min(score, 100)


def initialize_database():
    conn = sqlite3.connect(DB_PATH)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT,
            industry TEXT,
            location TEXT,
            website TEXT,
            contact_person TEXT,
            email TEXT,
            phone TEXT,
            description TEXT,
            source TEXT,
            lead_score INTEGER,
            created_at TEXT,
            updated_at TEXT,
            UNIQUE(company, website)
        )
    """)

    conn.commit()
    conn.close()


def save_leads(df):
    if df.empty:
        return 0

def initialize_database():
    conn = sqlite3.connect(DB_PATH)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT,
            industry TEXT,
            location TEXT,
            website TEXT,
            contact_person TEXT,
            email TEXT,
            phone TEXT,
            description TEXT,
            source TEXT,
            lead_score INTEGER,
            created_at TEXT,
            updated_at TEXT,
            UNIQUE(company, website)
        )
    """)

    conn.commit()
    conn.close()
    df = df.copy()

    required = [
        "company", "industry", "location", "website",
        "contact_person", "email", "phone",
        "description", "source"
    ]

    for col in required:
        if col not in df.columns:
            df[col] = ""

    for col in required:
        df[col] = df[col].apply(normalize)

    df["industry"] = df.apply(classify_industry, axis=1)
    df["lead_score"] = df.apply(score_lead, axis=1)

    now = datetime.now(timezone.utc).isoformat()
    df["created_at"] = now
    df["updated_at"] = now

    conn = sqlite3.connect(DB_PATH)
    inserted = 0

    for _, row in df.iterrows():
        if not row["company"]:
            continue

        cursor = conn.execute("""
            INSERT INTO leads (
                company, industry, location, website,
                contact_person, email, phone, description,
                source, lead_score, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(company, website) DO UPDATE SET
                industry=excluded.industry,
                location=excluded.location,
                contact_person=COALESCE(
                    NULLIF(excluded.contact_person, ''),
                    leads.contact_person
                ),
                email=COALESCE(
                    NULLIF(excluded.email, ''),
                    leads.email
                ),
                phone=COALESCE(
                    NULLIF(excluded.phone, ''),
                    leads.phone
                ),
                description=COALESCE(
                    NULLIF(excluded.description, ''),
                    leads.description
                ),
                source=excluded.source,
                lead_score=excluded.lead_score,
                updated_at=excluded.updated_at
        """, (
            row["company"], row["industry"], row["location"],
            row["website"], row["contact_person"], row["email"],
            row["phone"], row["description"], row["source"],
            int(row["lead_score"]), now, now
        ))

        inserted += cursor.rowcount

    conn.commit()
    conn.close()

    return inserted


def get_leads():
    initialize_database()

    conn = sqlite3.connect(DB_PATH)

    df = pd.read_sql_query(
        "SELECT * FROM leads ORDER BY lead_score DESC",
        conn
    )

    conn.close()
    return df


def get_top_leads(industry=None, limit=50):
    df = get_leads()

    if industry and industry != "All":
        df = df[df["industry"] == industry]

    return df.sort_values(
        by=["lead_score", "updated_at"],
        ascending=[False, False]
    ).head(limit)
