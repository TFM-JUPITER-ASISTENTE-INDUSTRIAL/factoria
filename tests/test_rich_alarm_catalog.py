import csv
import json
from pathlib import Path

CATALOG_DIR = Path(__file__).resolve().parents[1] / "data" / "alarm_catalogs"
RICH_CATALOG = CATALOG_DIR / "catalogo_completo_alarmas.json"
# Campos que solo existen en el catálogo rico y que se usarán en PostgreSQL y Qdrant.
RICH_FIELDS = {
    "description": str,
    "trigger_condition": str,
    "probable_causes": list,
    "production_impact": str,
    "product_quality_impact": str,
    "required_profile": str,
    "escalation_required": bool,
    "estimated_downtime_minutes": int,
    "loto_required": bool,
    "keywords": list,
    "rag_search_query": str,
}


def load_rich_catalog() -> list[dict]:
    with RICH_CATALOG.open(encoding="utf-8") as file:
        return json.load(file)


def load_csv_rows() -> dict[str, dict[str, str]]:
    rows = {}
    for path in sorted(CATALOG_DIR.glob("*.csv")):
        with path.open(encoding="utf-8-sig", newline="") as file:
            for row in csv.DictReader(file):
                rows[row["alarm_id"]] = row
    return rows

def test_rich_catalog_has_unique_alarms():
    alarms = load_rich_catalog()

    assert alarms, "el catálogo rico está vacío"
    assert len({alarm["alarm_id"] for alarm in alarms}) == len(alarms)

def test_rich_catalog_contains_the_same_alarms_as_csv():
    json_ids = {alarm["alarm_id"] for alarm in load_rich_catalog()}

    assert json_ids == set(load_csv_rows())


def test_rich_catalog_matches_csv_fields():
    csv_rows = load_csv_rows()

    for alarm in load_rich_catalog():
        row = csv_rows[alarm["alarm_id"]]
        for column, csv_value in row.items():
            json_value = alarm[column]
            # En los CSV las listas se guardan como texto separado por "|".
            if isinstance(json_value, list):
                json_value = "|".join(json_value)
            assert json_value == csv_value, f"{alarm['alarm_id']}: {column} no coincide"


def test_rich_catalog_fields_are_present_and_typed():
    for alarm in load_rich_catalog():
        for field, expected_type in RICH_FIELDS.items():
            value = alarm[field]
            assert isinstance(value, expected_type), f"{alarm['alarm_id']}: {field}"
            if expected_type in (str, list):
                assert value, f"{alarm['alarm_id']}: {field} vacío"
        assert alarm["estimated_downtime_minutes"] > 0