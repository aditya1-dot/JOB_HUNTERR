import pandas as pd
import hashlib
import re
from datetime import datetime, timedelta
from typing import List, Optional, Union



def sha_job_id(site, url):
    raw = f"{site}|{url}"
    return hashlib.sha1(raw.encode()).hexdigest()

def detect_work_mode(desc: str, is_remote_flag):
    if not isinstance(desc, str):
        return "REMOTE" if is_remote_flag else "UNKNOWN"

    d = desc.lower()

    onsite = any(x in d for x in [
        "work from office", "on-site", "onsite", "in person", "wfo"
    ])
    remote = any(x in d for x in [
        "remote", "work from home", "wfh"
    ])

    if onsite and remote:
        return "HYBRID"
    if onsite:
        return "ONSITE"
    if remote:
        return "REMOTE"
    return "REMOTE" if is_remote_flag else "UNKNOWN"

def extract_experience(desc: str):
    if not isinstance(desc, str):
        return (None, None)

    d = desc.lower()

    if "fresher" in d:
        return (0, 1)

    match = re.search(r"(\d+)\s*[-–to]+\s*(\d+)\+?\s*years", d)
    if match:
        return int(match.group(1)), int(match.group(2))

    match = re.search(r"(\d+)\+?\s*years", d)
    if match:
        return int(match.group(1)), None

    return (None, None)

def extract_skills(desc: str, SKILLS: Optional[List[str]] = None):
    if not isinstance(desc, str):
        return []
    d = desc.lower()
    return sorted(set(s for s in SKILLS if s in d))

def detect_easy_apply(site, job_url_direct):
    return site == "linkedin" and pd.isna(job_url_direct)

def referral_allowed(desc: str):
    if not isinstance(desc, str):
        return True

    d = desc.lower()
    blockers = [
        "do not apply",
        "only",
        "strict criteria",
        "remote candidates do not apply"
    ]
    return not any(b in d for b in blockers)

def normalize_csvs(csv_files, output_csv, SKILLS: Optional[List[str]] = None):
    df = pd.concat([pd.read_csv(f) for f in csv_files], ignore_index=True)

    records = []

    for _, r in df.iterrows():
        desc = r.get("description", "")

        exp_min, exp_max = extract_experience(desc)

        record = {
            "job_id": sha_job_id(r["site"], r["job_url"]),
            "source_site": r["site"],
            "company": r["company"],
            "title": r["title"],
            "location": r.get("location"),
            "work_mode": detect_work_mode(desc, r.get("is_remote")),
            "job_url": r["job_url"],
            "apply_url": r["job_url_direct"] if pd.notna(r["job_url_direct"]) else r["job_url"],
            "date_posted": r.get("date_posted"),
            "posted_within_24h": (
                NOW - pd.to_datetime(r["date_posted"], errors="coerce")
                <= timedelta(hours=24)
                if pd.notna(r.get("date_posted")) else False
            ),
            "employment_type": (
                "FULL_TIME" if str(r.get("job_type")).lower() == "fulltime"
                else "UNKNOWN"
            ),
            "min_salary": r.get("min_amount"),
            "max_salary": r.get("max_amount"),
            "salary_period": r.get("salary_source"),
            "currency": r.get("currency"),
            "experience_min": exp_min,
            "experience_max": exp_max,
            "skills_extracted": ",".join(extract_skills(desc)),
            "easy_apply": detect_easy_apply(r["site"], r.get("job_url_direct")),
            "referral_allowed": referral_allowed(desc),
            "description": desc,
            "raw_source_id": r.get("id")
        }

        records.append(record)

    out = pd.DataFrame(records)
    out.drop_duplicates(subset=["job_id"], inplace=True)
    out.to_csv(output_csv, index=False)
