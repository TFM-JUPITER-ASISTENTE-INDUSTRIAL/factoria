import httpx

from src.retrieval.models import PlantAlarm, PlantAlarmDefinition, PlantMachine


class PlantClientError(RuntimeError):
    """Error al comunicarse con el servicio plant-api."""


class HttpPlantClient:
    """Cliente HTTP síncrono para consultar y resolver alarmas en plant-api."""

    def __init__(
        self,
        base_url: str,
        *,
        timeout: float = 10.0,
        client: httpx.Client | None = None,
    ) -> None:
        self._owns_client = client is None
        self._client = client or httpx.Client(
            base_url=base_url.rstrip("/"),
            timeout=timeout,
        )

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, str | int] | None = None,
        allow_not_found: bool = False,
    ) -> object | None:
        try:
            response = self._client.request(method, path, params=params)
        except httpx.HTTPError as exc:
            raise PlantClientError(f"Error de conexión con plant-api en {path}: {exc}") from exc

        if allow_not_found and response.status_code == httpx.codes.NOT_FOUND:
            return None

        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise PlantClientError(
                f"plant-api devolvió {response.status_code} en {path}: {response.text}"
            ) from exc

        return response.json()

    def list_machines(self) -> list[PlantMachine]:
        data = self._request("GET", "/machines")
        return [PlantMachine.model_validate(item) for item in data]  # type: ignore[union-attr]

    def list_alarms(
        self,
        *,
        status: str | None = None,
        machine_id: int | None = None,
    ) -> list[PlantAlarm]:
        params: dict[str, str | int] = {}
        if status is not None:
            params["status"] = status
        if machine_id is not None:
            params["machine_id"] = machine_id
        data = self._request("GET", "/alarms", params=params or None)
        return [PlantAlarm.model_validate(item) for item in data]  # type: ignore[union-attr]

    def get_alarm(self, alarm_id: int) -> PlantAlarm | None:
        data = self._request("GET", f"/alarms/{alarm_id}", allow_not_found=True)
        if data is None:
            return None
        return PlantAlarm.model_validate(data)

    def get_alarm_definition_by_code(
        self,
        alarm_code: str,
        *,
        machine_external_id: str | None = None,
    ) -> PlantAlarmDefinition | None:
        normalized_code = alarm_code.strip().upper()
        params: dict[str, str | int] = {}
        if machine_external_id:
            target = machine_external_id.strip().upper()
            machine = next(
                (
                    item
                    for item in self.list_machines()
                    if (item.external_id or "").upper() == target
                ),
                None,
            )
            if machine is None:
                return None
            params["machine_id"] = machine.machine_id

        data = self._request("GET", "/alarm-definitions", params=params or None)
        for item in data:  # type: ignore[union-attr]
            definition = PlantAlarmDefinition.model_validate(item)
            if definition.alarm_code.upper() == normalized_code:
                return definition
        return None

    def resolve_alarm(self, alarm_id: int) -> PlantAlarm:
        data = self._request("PATCH", f"/alarms/{alarm_id}/resolve")
        return PlantAlarm.model_validate(data)
