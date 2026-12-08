from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import Literal, Protocol, TypedDict

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from src.config.settings import AssistantSettings
from src.graph.router import RouteTarget, route_query
from src.prompts.copilot import DEFAULT_COPILOT_PROMPTS, CopilotPromptSet
from src.retrieval.models import AlarmKnowledgeFields
from src.retrieval.plant_client import PlantClientError
from src.retrieval.ports import KnowledgeRetriever, PlantClient
from src.schemas.contracts import ChatStreamRequest


class ChatGenerator(Protocol):
    """Puerto para generación de texto síncrona y en streaming."""

    def generate(self, system_prompt: str, user_prompt: str) -> str: ...

    def stream(self, system_prompt: str, user_prompt: str) -> Iterator[str]: ...


class OpenAIChatGenerator:
    """Adaptador real sobre ChatOpenAI para el Copiloto."""

    def __init__(self, settings: AssistantSettings) -> None:
        if not settings.openai_api_key:
            raise ValueError("Falta OPENAI_API_KEY en el entorno o en el archivo .env")
        self._llm = ChatOpenAI(
            model=settings.llm_model,
            api_key=settings.openai_api_key,
            temperature=0.1,
        )

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        response = self._llm.invoke(
            [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
        )
        return str(response.content)

    def stream(self, system_prompt: str, user_prompt: str) -> Iterator[str]:
        for chunk in self._llm.stream(
            [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
        ):
            if chunk.content:
                yield str(chunk.content)


class CopilotState(TypedDict, total=False):
    message: str
    machine_id: str | None
    alarm_code: str | None
    route: str
    resolved_alarm_code: str | None
    resolved_machine_id: str | None
    route_reason: str
    records: list[AlarmKnowledgeFields]
    sources: list[str]
    system_prompt: str
    user_prompt: str
    answer: str


class CopilotMetadataEvent(BaseModel):
    event: Literal["metadata"] = "metadata"
    route: str
    route_reason: str
    machine_id: str | None = None
    alarm_code: str | None = None
    sources: list[str] = Field(default_factory=list)
    loto_required: bool = False
    required_profiles: list[str] = Field(default_factory=list)
    requires_confirmation: bool = True


class CopilotTokenEvent(BaseModel):
    event: Literal["token"] = "token"
    content: str


class CopilotDoneEvent(BaseModel):
    event: Literal["done"] = "done"
    answer: str
    sources: list[str] = Field(default_factory=list)
    requires_confirmation: bool = True


CopilotStreamEvent = CopilotMetadataEvent | CopilotTokenEvent | CopilotDoneEvent


@dataclass(frozen=True)
class CopilotResult:
    route: str
    route_reason: str
    machine_id: str | None
    alarm_code: str | None
    sources: list[str]
    loto_required: bool
    required_profiles: list[str]
    answer: str
    requires_confirmation: bool = True


def _format_sources(records: Sequence[AlarmKnowledgeFields]) -> list[str]:
    return [f"{record.external_alarm_id} ({record.alarm_code})" for record in records]


class CopilotService:
    """Orquestador LangGraph del Copiloto con Router SQL vs RAG y soporte SSE."""

    def __init__(
        self,
        *,
        plant_client: PlantClient,
        knowledge_retriever: KnowledgeRetriever,
        generator: ChatGenerator,
        prompts: CopilotPromptSet = DEFAULT_COPILOT_PROMPTS,
        machine_aliases: Mapping[str, str] | None = None,
        rag_limit: int = 3,
    ) -> None:
        self._plant_client = plant_client
        self._retriever = knowledge_retriever
        self._generator = generator
        self._prompts = prompts
        self._extra_aliases = {k.lower(): v for k, v in (machine_aliases or {}).items()}
        self._cached_dynamic_aliases: dict[str, str] | None = None
        self._rag_limit = rag_limit
        self._context_graph = self._compile_context_graph()
        self._full_graph = self._compile_full_graph()

    def _resolve_machine_aliases(self) -> dict[str, str]:
        if self._cached_dynamic_aliases is None:
            dynamic: dict[str, str] = {}
            try:
                for machine in self._plant_client.list_machines():
                    if machine.external_id:
                        dynamic[machine.external_id.lower()] = machine.external_id
                        dynamic[machine.name.lower()] = machine.external_id
                self._cached_dynamic_aliases = dynamic
            except PlantClientError:
                return dict(self._extra_aliases)
        return {**self._cached_dynamic_aliases, **self._extra_aliases}

    def _route_node(self, state: CopilotState) -> CopilotState:
        decision = route_query(
            state["message"],
            alarm_code=state.get("alarm_code"),
            machine_id=state.get("machine_id"),
            machine_aliases=self._resolve_machine_aliases(),
        )
        return {
            "route": decision.target.value,
            "resolved_alarm_code": decision.alarm_code,
            "resolved_machine_id": decision.machine_id,
            "route_reason": decision.reason,
        }

    def _select_branch(self, state: CopilotState) -> str:
        return "fetch_sql" if state["route"] == RouteTarget.SQL.value else "search_rag"

    def _fetch_sql_node(self, state: CopilotState) -> CopilotState:
        code = state.get("resolved_alarm_code") or ""
        definition = self._plant_client.get_alarm_definition_by_code(
            code,
            machine_external_id=state.get("resolved_machine_id"),
        )
        records: list[AlarmKnowledgeFields] = [definition] if definition else []
        return {"records": records, "sources": _format_sources(records)}

    def _search_rag_node(self, state: CopilotState) -> CopilotState:
        hits = self._retriever.search(
            state["message"],
            machine_id=state.get("resolved_machine_id"),
            limit=self._rag_limit,
        )
        records: list[AlarmKnowledgeFields] = list(hits)
        return {"records": records, "sources": _format_sources(records)}

    def _build_prompt_node(self, state: CopilotState) -> CopilotState:
        records = state.get("records") or []
        if not records:
            return {
                "system_prompt": self._prompts.system_prompt,
                "user_prompt": "",
                "answer": self._prompts.no_match_message,
            }
        return {
            "system_prompt": self._prompts.system_prompt,
            "user_prompt": self._prompts.build_user_prompt(state["message"], records),
        }

    def _generate_node(self, state: CopilotState) -> CopilotState:
        if state.get("answer"):
            return {}
        answer = self._generator.generate(state["system_prompt"], state["user_prompt"])
        return {"answer": answer}

    def _add_retrieval_nodes(self, builder: StateGraph) -> None:
        builder.add_node("route", self._route_node)
        builder.add_node("fetch_sql", self._fetch_sql_node)
        builder.add_node("search_rag", self._search_rag_node)
        builder.add_node("build_prompt", self._build_prompt_node)
        builder.add_edge(START, "route")
        builder.add_conditional_edges(
            "route",
            self._select_branch,
            {"fetch_sql": "fetch_sql", "search_rag": "search_rag"},
        )
        builder.add_edge("fetch_sql", "build_prompt")
        builder.add_edge("search_rag", "build_prompt")

    def _compile_context_graph(self):
        builder = StateGraph(CopilotState)
        self._add_retrieval_nodes(builder)
        builder.add_edge("build_prompt", END)
        return builder.compile()

    def _compile_full_graph(self):
        builder = StateGraph(CopilotState)
        self._add_retrieval_nodes(builder)
        builder.add_node("generate", self._generate_node)
        builder.add_edge("build_prompt", "generate")
        builder.add_edge("generate", END)
        return builder.compile()

    def _initial_state(self, request: ChatStreamRequest) -> CopilotState:
        return {
            "message": request.message,
            "machine_id": request.machine_id,
            "alarm_code": request.alarm_code,
        }

    @staticmethod
    def _extract_metadata(state: CopilotState) -> CopilotMetadataEvent:
        records = state.get("records") or []
        profiles = sorted(
            {record.required_profile for record in records if record.required_profile}
        )
        return CopilotMetadataEvent(
            route=state.get("route", RouteTarget.RAG.value),
            route_reason=state.get("route_reason", ""),
            machine_id=state.get("resolved_machine_id"),
            alarm_code=state.get("resolved_alarm_code"),
            sources=state.get("sources") or [],
            loto_required=any(record.loto_required for record in records),
            required_profiles=profiles,
            requires_confirmation=True,
        )

    def run(self, request: ChatStreamRequest) -> CopilotResult:
        state = self._full_graph.invoke(self._initial_state(request))
        meta = self._extract_metadata(state)
        return CopilotResult(
            route=meta.route,
            route_reason=meta.route_reason,
            machine_id=meta.machine_id,
            alarm_code=meta.alarm_code,
            sources=meta.sources,
            loto_required=meta.loto_required,
            required_profiles=meta.required_profiles,
            answer=state.get("answer", ""),
            requires_confirmation=True,
        )

    def stream(self, request: ChatStreamRequest) -> Iterator[CopilotStreamEvent]:
        state = self._context_graph.invoke(self._initial_state(request))
        meta = self._extract_metadata(state)
        yield meta

        fallback_answer = state.get("answer")
        if fallback_answer:
            yield CopilotTokenEvent(content=fallback_answer)
            yield CopilotDoneEvent(
                answer=fallback_answer,
                sources=meta.sources,
                requires_confirmation=True,
            )
            return

        chunks: list[str] = []
        for token in self._generator.stream(state["system_prompt"], state["user_prompt"]):
            chunks.append(token)
            yield CopilotTokenEvent(content=token)

        full_answer = "".join(chunks)
        yield CopilotDoneEvent(
            answer=full_answer,
            sources=meta.sources,
            requires_confirmation=True,
        )
