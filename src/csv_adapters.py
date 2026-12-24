from pathlib import Path
from typing import Mapping, Sequence

import pandas as pd


SUPPORTED_VENDORS = {"capital_iq", "lseg_workspace", "factiva", "dnb"}
FINANCIAL_TEMPLATE_COLUMNS = [
    "company", "period_end", "metric", "value", "currency", "unit",
    "consolidation_basis", "source_reference", "source_page",
]
EVIDENCE_TEMPLATE_COLUMNS = [
    "entity", "publication_date", "record_type", "title", "value", "unit",
    "currency", "source_reference", "source_page",
]


def import_authorized_csv(
    path: str | Path,
    vendor: str,
    column_map: Mapping[str, str],
    required_fields: Sequence[str],
    authorized_export: bool = False,
) -> pd.DataFrame:
    """Normalize a user-supplied export; this function does not access vendor platforms."""
    vendor_key = vendor.strip().lower().replace(" ", "_")
    if vendor_key not in SUPPORTED_VENDORS:
        raise ValueError(f"Unsupported vendor: {vendor}")
    if not authorized_export:
        raise PermissionError("Confirm that this export is authorized before importing")
    source = pd.read_csv(path)
    missing_map = set(required_fields).difference(column_map)
    if missing_map:
        raise ValueError(f"Column map is missing required fields: {sorted(missing_map)}")
    missing_columns = {
        column_map[field] for field in required_fields if column_map[field] not in source.columns
    }
    if missing_columns:
        raise ValueError(f"Export is missing mapped columns: {sorted(missing_columns)}")
    normalized = pd.DataFrame({
        field: source[column_map[field]] for field in required_fields
    })
    normalized.insert(0, "source_vendor", vendor_key)
    normalized.insert(1, "source_file", Path(path).name)
    return normalized
