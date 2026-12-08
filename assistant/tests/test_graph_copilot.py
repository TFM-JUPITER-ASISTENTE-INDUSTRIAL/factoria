from collections.abc import Iterator

from src.graph.copilot import CopilotService
from src.graph.router import RouteTarget, route_query
from src.prompts.copilot import CopilotPromptSet
from src.retrieval.models import KnowledgeHit, PlantAlarmDefinition, PlantMachine
from src.schemas.contracts import ChatStreamRequest


class FakePlantClient:
    def __init__(
        self,
        definitions: dict[str, PlantAlarmDefinition],
        machines: list[PlantMachine] | None = None,
    ) -> None:
        self._definitions = definitions
        self._machines = machines or []
        self.calls: list[tuple[str, str | None]] = []

    def list_machines(self) -> list[PlantMachine]:
        return list(self._machines)

    def get_alarm_definition_by_code(
        self,
        alarm_code: str,
        *,
        machine_external_id: str | None = None,
    ) -> PlantAlarmDefinition | None:
        self.calls.append((alarm_code, machine_external_id))
        return self._definitions.get(alarm_code.upper())


class FakeRetriever:
    def __init__(self, hits: list[KnowledgeHit]) -> None:
        self._hits = hits
        self.calls: list[tuple[str, str | None]] = []

    def search(
        self,
        query: str,
        *,
        machine_id: str | None = None,
        severity: str | None = None,
        required_profile: str | None = None,
        loto_required: bool | None = None,
        limit: int = 5,
    ) -> list[KnowledgeHit]:
        self.calls.append((query, machine_id))
        filtered = [
            hit for hit in self._hits
            if machine_id is None or hit.machine_id == machine_id
        ]
        return filtered[:limit]


class FakeChatGenerator:
    def __init__(self) -> None:
        self.prompts: list[tuple[str, str]] = []

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        self.prompts.append((system_prompt, user_prompt))
        return f"Guia generada: {user_prompt.splitlines()[1]}"

    def stream(self, system_prompt: str, user_prompt: str) -> Iterator[str]:
        self.prompts.append((system_prompt, user_prompt))
        yield from ("Paso 1: ", "Aplicar LOTO ", "y validar.")


def _sample_definition() -> PlantAlarmDefinition:
    return PlantAlarmDefinition(
        definition_id=1,
        machine_id=1,
        external_alarm_id="ALM-DEN-0002",
        alarm_code="DEN-0002",
        alarm_name="Atasco de bandeja en desapiladora",
        severity="CRITICAL_ERROR",
        component="Separador de bandejas",
        description="Bandeja cruzada en guia de salida.",
        probable_causes=["Bandeja deformada"],
        immediate_safety_actions=["Aplicar LOTO antes de intervenir"],
        resolution_steps=["Retirar bandeja atascada"],
        reset_conditions=["Rearmar seta de emergencia"],
        restart_validation=["Comprobar 3 ciclos en vacio"],
        required_profile="MAINTENANCE",
        loto_required=True,
        estimated_downtime_minutes=20,
    )


def _sample_hit() -> KnowledgeHit:
    return KnowledgeHit(
        external_alarm_id="ALM-ENC-0004",
        alarm_code="ENC-0004",
        alarm_name="Vibracion anomala en cabezal de encajado",
        severity="ERROR",
        machine_id="ENCAJADORA-01",
        machine_name="Encajadora",
        component="Cabezal",
        description="Ruido metalico y vibracion durante el descenso.",
        probable_causes=["Rodamiento desgastado"],
        immediate_safety_actions=["Detener ciclo automatico"],
        resolution_steps=["Inspeccionar rodamiento y ajustar"],
        reset_conditions=["Confirmar rearme en HMI"],
        restart_validation=["Verificar nivel de ruido nominal"],
        required_profile="MAINTENANCE",
        loto_required=False,
        estimated_downtime_minutes=15,
        score=0.89,
    )


def test_router_selects_sql_on_generic_code_and_rag_on_symptom() -> None:
    by_explicit = route_query("revisar alarma", alarm_code="den-0002")
    assert by_explicit.target == RouteTarget.SQL
    assert by_explicit.alarm_code == "DEN-0002"

    by_new_machine_code = route_query("que hago con la alarma PAL-0123?")
    assert by_new_machine_code.target == RouteTarget.SQL
    assert by_new_machine_code.alarm_code == "PAL-0123"

    by_symptom_without_aliases = route_query("hay un ruido raro en la empacadora")
    assert by_symptom_without_aliases.target == RouteTarget.RAG
    assert by_symptom_without_aliases.machine_id is None

    by_symptom_with_aliases = route_query(
        "hay un ruido raro en la empacadora",
        machine_aliases={"empacadora": "ENCAJADORA-01"},
    )
    assert by_symptom_with_aliases.target == RouteTarget.RAG
    assert by_symptom_with_aliases.machine_id == "ENCAJADORA-01"


def test_copilot_sql_route_fetches_plant_api_and_flags_loto() -> None:
    plant = FakePlantClient({"DEN-0002": _sample_definition()})
    retriever = FakeRetriever([])
    generator = FakeChatGenerator()
    service = CopilotService(
        plant_client=plant,
        knowledge_retriever=retriever,
        generator=generator,
    )

    result = service.run(ChatStreamRequest(message="Como resuelvo DEN-0002?"))

    assert result.route == "sql"
    assert plant.calls == [("DEN-0002", None)]
    assert retriever.calls == []
    assert result.sources == ["ALM-DEN-0002 (DEN-0002)"]
    assert result.loto_required is True
    assert result.required_profiles == ["MAINTENANCE"]
    assert result.requires_confirmation is True
    assert "LOTO: True" in generator.prompts[0][1]


def test_copilot_rag_route_filters_by_injected_machine_aliases() -> None:
    plant = FakePlantClient({})
    retriever = FakeRetriever([_sample_hit()])
    generator = FakeChatGenerator()
    service = CopilotService(
        plant_client=plant,
        knowledge_retriever=retriever,
        generator=generator,
        machine_aliases={"empacadora": "ENCAJADORA-01"},
    )

    result = service.run(ChatStreamRequest(message="hay un ruido raro en la empacadora"))

    assert result.route == "rag"
    assert retriever.calls == [("hay un ruido raro en la empacadora", "ENCAJADORA-01")]
    assert result.machine_id == "ENCAJADORA-01"
    assert result.sources == ["ALM-ENC-0004 (ENC-0004)"]
    assert result.loto_required is False


def test_copilot_accepts_custom_prompt_set_for_other_factories() -> None:
    plant = FakePlantClient({"DEN-0002": _sample_definition()})
    retriever = FakeRetriever([])
    generator = FakeChatGenerator()
    custom_prompts = CopilotPromptSet(
        system_prompt="Prompt especifico de Planta Automocion Zaragoza.",
        no_match_message="Sin coincidencia en Planta Zaragoza.",
    )
    service = CopilotService(
        plant_client=plant,
        knowledge_retriever=retriever,
        generator=generator,
        prompts=custom_prompts,
    )

    service.run(ChatStreamRequest(message="DEN-0002"))
    assert generator.prompts[0][0] == "Prompt especifico de Planta Automocion Zaragoza."

    missing = service.run(ChatStreamRequest(message="PAL-9999"))
    assert missing.answer == "Sin coincidencia en Planta Zaragoza."


def test_copilot_missing_code_returns_safe_fallback_without_llm() -> None:
    plant = FakePlantClient({})
    retriever = FakeRetriever([])
    generator = FakeChatGenerator()
    service = CopilotService(
        plant_client=plant,
        knowledge_retriever=retriever,
        generator=generator,
    )

    result = service.run(ChatStreamRequest(message="revisar DEN-9999"))

    assert result.route == "sql"
    assert result.sources == []
    assert generator.prompts == []
    assert "No se ha encontrado" in result.answer


def test_copilot_stream_emits_metadata_tokens_and_done() -> None:
    plant = FakePlantClient({"DEN-0002": _sample_definition()})
    retriever = FakeRetriever([])
    generator = FakeChatGenerator()
    service = CopilotService(
        plant_client=plant,
        knowledge_retriever=retriever,
        generator=generator,
    )

    events = list(service.stream(ChatStreamRequest(message="DEN-0002")))

    assert events[0].event == "metadata"
    assert events[0].loto_required is True
    tokens = [event.content for event in events if event.event == "token"]
    assert tokens == ["Paso 1: ", "Aplicar LOTO ", "y validar."]
    assert events[-1].event == "done"
    assert events[-1].answer == "Paso 1: Aplicar LOTO y validar."
    assert events[-1].requires_confirmation is True
