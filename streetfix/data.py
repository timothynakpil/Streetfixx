from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Iterable

import pandas as pd

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "reports.csv"


def load_reports() -> pd.DataFrame:
    """Load reports from the CSV file."""
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Report data not found at {DATA_PATH}")
    return pd.read_csv(DATA_PATH, parse_dates=["created_at"])


def save_reports(reports: pd.DataFrame) -> None:
    """Persist the reports back to CSV."""
    reports.to_csv(DATA_PATH, index=False)


def create_report(
    reports: pd.DataFrame,
    *,
    area_name: str,
    province: str,
    region: str,
    issue_type: str,
    severity: int,
    status: str,
    latitude: float,
    longitude: float,
    description: str,
    created_at: datetime | None = None,
) -> pd.DataFrame:
    """Append a new report to the dataset and return the updated frame."""
    created = created_at or datetime.utcnow()
    new_id = int(reports["id"].max() + 1 if not reports.empty else 1)
    new_row = {
        "id": new_id,
        "area_name": area_name,
        "province": province,
        "region": region,
        "issue_type": issue_type,
        "status": status,
        "severity": severity,
        "latitude": latitude,
        "longitude": longitude,
        "created_at": created,
        "description": description,
    }
    updated = pd.concat([reports, pd.DataFrame([new_row])], ignore_index=True)
    return updated


def filter_by_regions(reports: pd.DataFrame, regions: Iterable[str]) -> pd.DataFrame:
    """Filter reports by selected regions."""
    region_set = set(regions)
    if not region_set:
        return reports
    return reports[reports["region"].isin(region_set)]
