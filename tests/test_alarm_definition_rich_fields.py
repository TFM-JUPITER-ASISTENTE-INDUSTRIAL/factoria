import json
from pathlib import Path

import pytest

from src.api.schemas.alarm_schema import AlarmDefinitionResponse
from src.storage.entities.alarm_definition_orm import AlarmDefinitionORM
from src.storage.importers.alarm_catalog_importer import (
    RICH_CATALOG_FILE,
    RICH_FIELDS,
    load_catalog_rows,
    load_rich_details,
)
from src.storage.repositories.alarm_definition_repository import (
    AlarmDefinitionRepository,
)

CATALOG_DIR = Path(__file__).resolve().parents[1] / "data" / "alarm_catalogs"


def test_rich_details_are_loaded_for_every_real_alarm():
    alarm_ids = {row.alarm_id for row in load_catalog_rows(CATALOG_DIR)}

    details = load_rich_details(CATALOG_DIR, alarm_ids)

    assert details.keys() == alarm_ids
    tray_jam = details["ALM-DEN-0002"]
    assert set(tray_jam) == set(RICH_FIELDS)
    assert tray_jam["loto_required"] is True
    assert tray_jam["required_profile"] == "MAINTENANCE"
    assert tray_jam["estimated_downtime_minutes"] == 30
    assert len(tray_jam["resolution_steps"]) == 8


def test_rich_details_are_optional_without_json(tmp_path):
    assert load_rich_details(tmp_path, {"ALM-TEST-0001"}) == {}


def test_rich_details_reject_catalog_mismatch(tmp_path):
    (tmp_path / RICH_CATALOG_FILE).write_text(
        json.dumps([{"alarm_id": "ALM-TEST-0002"}]), encoding="utf-8",
    )

    with pytest.raises(ValueError, match="no coincide con los CSV"):
        load_rich_details(tmp_path, {"ALM-TEST-0001"})


def test_rich_details_reject_duplicate_alarm_id(tmp_path):
    (tmp_path / RICH_CATALOG_FILE).write_text(
        json.dumps([{"alarm_id": "ALM-TEST-0001"}, {"alarm_id": "ALM-TEST-0001"}]),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="duplicado"):
        load_rich_details(tmp_path, {"ALM-TEST-0001"})


def test_alarm_definition_response_exposes_rich_fields():
    row = AlarmDefinitionORM(
        id=2, external_alarm_id="ALM-DEN-0002", machine_id=1, sensor_id=None,
        alarm_code="DEN-0002", alarm_name="Atasco de bandeja", tag_id="PONTIA.TRAY.JAM",
        component="Zona de extraccion", severity="CRITICAL_ERROR",
        description="Bandeja atascada", probable_causes=["Bandeja deformada"],
        immediate_safety_actions=["Aplicar LOTO"], resolution_steps=["Retirar bandeja"],
        reset_conditions=["Zona libre"], restart_validation=["10 ciclos en vacio"],
        required_profile="MAINTENANCE", loto_required=True, estimated_downtime_minutes=30,
    )

    definition = AlarmDefinitionRepository._to_domain(row)
    response = AlarmDefinitionResponse.model_validate(definition).model_dump()

    for field in RICH_FIELDS:
        assert response[field] == getattr(row, field)
