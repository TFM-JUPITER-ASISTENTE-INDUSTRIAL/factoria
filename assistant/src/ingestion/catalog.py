import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

# Espacio de nombres fijo: el mismo alarm_id genera siempre el mismo identificador.
NAMESPACE_FACTORIA = uuid5(NAMESPACE_URL, "factoria:alarm-catalog")


@dataclass(frozen=True)
class AlarmDocument:
    point_id: str
    text: str
    payload: dict[str, object]


def load_catalog(path: Path) -> list[dict[str, object]]:
    """Lee el catálogo rico y rechaza alarm_id duplicados."""
    with path.open(encoding="utf-8") as file:
        alarms = json.load(file)
    alarm_ids = [alarm["alarm_id"] for alarm in alarms]
    if len(alarm_ids) != len(set(alarm_ids)):
        raise ValueError(f"{path.name}: hay alarm_id duplicados")
    return alarms


def point_id_for(alarm_id: str) -> str:
    return str(uuid5(NAMESPACE_FACTORIA, alarm_id))


def sensor_type_from_tag(tag_id: str) -> str:
    """Mismo criterio que el importador de planta: segmento anterior al fallo."""
    return tag_id.split(".")[-2]


def build_text(alarm: dict[str, object]) -> str:
    """Texto que se vectoriza: describe el problema con las palabras del operario."""
    return "\n".join([
        f"{alarm['alarm_name']}.",
        f"Maquina: {alarm['machine_name']}. Componente: {alarm['component']}.",
        str(alarm["description"]),
        "Causas probables: " + "; ".join(alarm["probable_causes"]),
        "Palabras clave: " + ", ".join(alarm["keywords"]),
        "Pasos de resolucion: " + "; ".join(alarm["resolution_steps"]),
    ])


def content_hash(text: str, alarm: dict[str, object]) -> str:
    """Huella del texto y de la ficha: si no cambia, no hace falta volver a indexar."""
    content = json.dumps({"text": text, "alarm": alarm}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def build_document(alarm: dict[str, object]) -> AlarmDocument:
    text = build_text(alarm)
    payload = {
        **alarm,
        "sensor_type": sensor_type_from_tag(str(alarm["tag_id"])),
        "content_hash": content_hash(text, alarm),
    }
    return AlarmDocument(point_id=point_id_for(str(alarm["alarm_id"])), text=text, payload=payload)
