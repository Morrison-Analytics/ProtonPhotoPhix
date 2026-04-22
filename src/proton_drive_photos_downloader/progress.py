import csv
from datetime import datetime
from pathlib import Path


PROGRESS_HEADERS = ["Month", "Year", "Status", "FileName", "DownloadedAt", "Notes"]
TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S"


def load_completed_months(csv_path: Path) -> set[str]:
    """Return a set of 'Month YYYY' strings that are already marked as downloaded."""
    completed: set[str] = set()
    if not csv_path.exists():
        return completed

    with csv_path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row.get("Status") == "Downloaded":
                completed.add(f"{row['Month']} {row['Year']}")
    return completed


def append_progress_row(
    csv_path: Path,
    *,
    month: str,
    year: int,
    status: str,
    filename: str,
    notes: str = "",
    downloaded_at: datetime | None = None,
) -> None:
    """Append one progress row, creating the file and header if needed."""
    timestamp = downloaded_at or datetime.now()
    write_header = not csv_path.exists()

    with csv_path.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        if write_header:
            writer.writerow(PROGRESS_HEADERS)
        writer.writerow(
            [
                month,
                year,
                status,
                filename,
                timestamp.strftime(TIMESTAMP_FORMAT),
                notes,
            ]
        )
