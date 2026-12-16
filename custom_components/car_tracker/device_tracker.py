import logging
import math
import aiohttp
import voluptuous as vol
from homeassistant.components.device_tracker import SourceType, TrackerEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv, entity_platform, entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.util import dt as dt_util

from .const import (
    CONF_CAR_NAME,
    CONF_CAR_MAC,
    CONF_DRIVERS,
    CONF_DRIVER_TRACKER,
    CONF_DRIVER_BT,
    CONF_DRIVER_AA,
)

_LOGGER = logging.getLogger(__name__)
MAX_HISTORY = 10


def _calcular_distancia_metros(lat1: float, lon1: float, lat2: float, lon2: float) -> int:
    """Calcula la distancia en metros entre dos coordenadas GPS (Fórmula de Haversine)."""
    radio_tierra = 6371000
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(radio_tierra * c)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([CarTrackerEntity(hass, entry)])

    platform = entity_platform.async_get_current_platform()
    platform.async_register_entity_service(
        "clear_history",
        {},
        "async_clear_history",
    )
    platform.async_register_entity_service(
        "park_here",
        {vol.Required("tracker_entity_id"): cv.entity_id},
        "async_park_here",
    )


class CarTrackerEntity(TrackerEntity, RestoreEntity):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self._car_name = entry.data[CONF_CAR_NAME]
        self._car_mac = entry.data[CONF_CAR_MAC].strip().upper()
        self._drivers = entry.data[CONF_DRIVERS]

        self._attr_name = self._car_name
        self._attr_unique_id = f"car_tracker_{entry.entry_id}"
        self._attr_icon = "mdi:car"

        self._latitude: float | None = None
        self._longitude: float | None = None
        self._accuracy: int = 10
        self._active_driver: str | None = None
        self._last_driver: str | None = None
        self._is_driving: bool = False
        self._address: str = "Desconocida"
        self._address_source: str = "Desconocida"
        self._parked_since: str | None = None
        self._distances: dict[str, int] = {}
        self._history: list[dict] = []

    @property
    def source_type(self) -> SourceType:
        return SourceType.GPS

    @property
    def latitude(self) -> float | None:
        return self._latitude

    @property
    def longitude(self) -> float | None:
        return self._longitude

    @property
    def location_accuracy(self) -> int:
        return self._accuracy

    @property
    def _maps_url(self) -> str | None:
        if self._latitude is not None and self._longitude is not None:
            return f"https://google.com/maps/search/?api=1&query={self._latitude},{self._longitude}"
        return None

    @property
    def extra_state_attributes(self) -> dict:
        return {
            "estado": "En movimiento" if self._is_driving else "Aparcado",
            "conductor_actual": self._active_driver or "Ninguno",
            "ultimo_conductor": self._last_driver or "Ninguno",
            "direccion": self._address,
            "fuente_direccion": self._address_source,
            "maps_url": self._maps_url,
            "aparcado_desde": self._parked_since,
            "distancias_conductores": self._distances,
            "historial_aparcamientos": self._history,
            "mac_bluetooth": self._car_mac,
        }

    async def async_clear_history(self) -> None:
        """Servicio para vaciar el historial de aparcamientos del vehículo."""
        self._history = []
        self.async_write_ha_state()

    async def async_park_here(self, tracker_entity_id: str) -> None:
        """Servicio para fijar manualmente la posición del vehículo desde un móvil."""
        self._copy_gps_from(tracker_entity_id)
        self._is_driving = False
        self._active_driver = None
        self._last_driver = tracker_entity_id
        self._parked_since = dt_util.now().isoformat()
        self._update_distances()
        self.async_write_ha_state()
        await self._process_parking_event()

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()

        last_state = await self.async_get_last_state()
        if last_state and last_state.attributes:
            self._latitude = last_state.attributes.get("latitude")
            self._longitude = last_state.attributes.get("longitude")
            self._accuracy = last_state.attributes.get("gps_accuracy", 10)
            self._address = last_state.attributes.get("direccion", "Desconocida")
            self._last_driver = last_state.attributes.get("ultimo_conductor")
            self._parked_since = last_state.attributes.get("aparcado_desde")
            saved_history = last_state.attributes.get("historial_aparcamientos")
            if isinstance(saved_history, list):
                self._history = saved_history

        entities_to_watch = []
        for driver in self._drivers:
            entities_to_watch.append(driver[CONF_DRIVER_TRACKER])
            entities_to_watch.append(driver[CONF_DRIVER_BT])
            if driver.get(CONF_DRIVER_AA):
                entities_to_watch.append(driver[CONF_DRIVER_AA])

        self.async_on_remove(
            async_track_state_change_event(
                self.hass, entities_to_watch, self._handle_state_change
            )
        )
        self._evaluate_drivers()

    def _is_driver_connected(self, driver: dict) -> bool:
        bt_state = self.hass.states.get(driver[CONF_DRIVER_BT])
        bt_connected = False
        if bt_state and bt_state.attributes:
            paired = bt_state.attributes.get("connected_paired_devices", [])
            if isinstance(paired, list):
                bt_connected = any(self._car_mac in str(dev).upper() for dev in paired)
            elif isinstance(paired, str):
                bt_connected = self._car_mac in paired.upper()

        aa_connected = False
        if driver.get(CONF_DRIVER_AA):
            aa_state = self.hass.states.get(driver[CONF_DRIVER_AA])
            if aa_state and aa_state.state == "on":
                if bt_state and bt_state.attributes:
                    paired = bt_state.attributes.get("connected_paired_devices", [])
                    if not paired or bt_connected:
                        aa_connected = True

        return bt_connected or aa_connected

    @callback
    def _handle_state_change(self, event) -> None:
        self._evaluate_drivers()

    def _evaluate_drivers(self) -> None:
        connected_driver_tracker = None

        for driver in self._drivers:
            if self._is_driver_connected(driver):
                connected_driver_tracker = driver[CONF_DRIVER_TRACKER]
                break

        if connected_driver_tracker:
            self._is_driving = True
            self._active_driver = connected_driver_tracker
            self._last_driver = connected_driver_tracker
            self._address = "En movimiento..."
            self._address_source = "En movimiento..."
            self._parked_since = None
            self._copy_gps_from(connected_driver_tracker)
        elif self._is_driving:
            if self._active_driver:
                self._copy_gps_from(self._active_driver)
            self._is_driving = False
            self._active_driver = None
            self._parked_since = dt_util.now().isoformat()
            self.hass.async_create_task(self._process_parking_event())

        self._update_distances()
        self.async_write_ha_state()

    def _copy_gps_from(self, tracker_entity_id: str) -> None:
        state = self.hass.states.get(tracker_entity_id)
        if state and state.attributes:
            lat = state.attributes.get("latitude")
            lon = state.attributes.get("longitude")
            if lat is not None and lon is not None:
                self._latitude = lat
                self._longitude = lon
                self._accuracy = state.attributes.get("gps_accuracy", 10)

    def _update_distances(self) -> None:
        if self._latitude is None or self._longitude is None:
            return

        new_distances = {}
        for driver in self._drivers:
            tracker_id = driver[CONF_DRIVER_TRACKER]
            if self._is_driving and self._active_driver == tracker_id:
                new_distances[tracker_id] = 0
                continue

            state = self.hass.states.get(tracker_id)
            if state and state.attributes:
                d_lat = state.attributes.get("latitude")
                d_lon = state.attributes.get("longitude")
                if d_lat is not None and d_lon is not None:
                    new_distances[tracker_id] = _calcular_distancia_metros(
                        self._latitude, self._longitude, d_lat, d_lon
                    )
        self._distances = new_distances

    def _get_driver_friendly_name(self, tracker_entity_id: str | None) -> str:
        """Busca la entidad person.* asociada al device_tracker para devolver el nombre del usuario."""
        if not tracker_entity_id:
            return "Desconocido"

        for person_state in self.hass.states.async_all("person"):
            trackers = person_state.attributes.get("device_trackers", [])
            if tracker_entity_id in trackers:
                return person_state.attributes.get("friendly_name", person_state.name)

        driver_state = self.hass.states.get(tracker_entity_id)
        if driver_state and driver_state.attributes:
            return driver_state.attributes.get("friendly_name", tracker_entity_id)

        return tracker_entity_id

    def _find_geocoded_sensor(self, tracker_entity_id: str) -> str | None:
        """Busca automáticamente el sensor geocoded_location asociado al dispositivo del tracker."""
        ent_reg = er.async_get(self.hass)
        tracker_entry = ent_reg.async_get(tracker_entity_id)

        if tracker_entry and tracker_entry.device_id:
            device_entities = er.async_entries_for_device(ent_reg, tracker_entry.device_id)
            for entry in device_entities:
                if entry.domain == "sensor" and (
                    "geocoded_location" in entry.entity_id
                    or (entry.unique_id and "geocoded_location" in entry.unique_id)
                ):
                    return entry.entity_id

        object_id = tracker_entity_id.split(".", 1)[-1]
        candidate = f"sensor.{object_id}_geocoded_location"
        if self.hass.states.get(candidate):
            return candidate

        return None

    def _get_address_from_driver_phone(self) -> str | None:
        """Extrae la calle y número del sensor geocodificado nativo del móvil."""
        if not self._last_driver:
            return None

        geocoded_entity_id = self._find_geocoded_sensor(self._last_driver)
        if not geocoded_entity_id:
            return None

        geo_state = self.hass.states.get(geocoded_entity_id)
        if not geo_state or geo_state.state in ("unknown", "unavailable", "", None):
            return None

        attrs = geo_state.attributes or {}
        calle = attrs.get("Thoroughfare") or attrs.get("thoroughfare") or ""
        numero = attrs.get("SubThoroughfare") or attrs.get("sub_thoroughfare") or ""
        ciudad = attrs.get("Locality") or attrs.get("locality") or attrs.get("SubAdminArea") or ""

        if calle:
            partes = [p for p in [f"{calle} {numero}".strip(), ciudad] if p]
            return ", ".join(partes)

        raw_state = str(geo_state.state).strip()
        if raw_state and raw_state.lower() not in ("unknown", "unavailable"):
            partes_raw = [p.strip() for p in raw_state.split(",")]
            if len(partes_raw) >= 2:
                return f"{partes_raw[0]}, {partes_raw[1]}"
            return raw_state

        return None


    async def _process_parking_event(self) -> None:
        """Obtiene la dirección al aparcar (1º móvil -> 2º Nominatim) y guarda en historial."""
        if self._latitude is None or self._longitude is None:
            return

        # 1. Prioridad: Sensor nativo geocoded_location del móvil
        phone_address = self._get_address_from_driver_phone()

        if phone_address:
            self._address = phone_address
            self._address_source = "Móvil"
        else:
            if self._latitude is None or self._longitude is None:
                return

            url = (
                f"https://nominatim.openstreetmap.org/reverse"
                f"?format=jsonv2&lat={self._latitude}&lon={self._longitude}&zoom=19&addressdetails=1&accept-language=es"
            )
            headers = {"User-Agent": "HomeAssistant-CarTracker/1.1.5"}

            try:
                session = async_get_clientsession(self.hass)
                async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                    if resp.status == 200:
                        self._address_source = "Nominatim"
                        data = await resp.json()
                        addr = data.get("address", {})
                        calle = addr.get("road") or addr.get("pedestrian") or addr.get("suburb") or ""
                        numero = addr.get("house_number", "")
                        ciudad = addr.get("city") or addr.get("town") or addr.get("village") or ""

                        # Si house_number viene vacío, intentamos rescatar el número del inicio de display_name
                        if not numero and data.get("display_name"):
                            primer_elemento = data["display_name"].split(",")[0].strip()
                            if primer_elemento.isdigit() or (len(primer_elemento) <= 5 and any(c.isdigit() for c in primer_elemento)):
                                numero = primer_elemento

                        partes = [p for p in [f"{calle} {numero}".strip(), ciudad] if p]
                        self._address = ", ".join(partes) if partes else data.get("display_name", "Dirección no disponible")
                    else:
                        self._address = "Dirección no disponible"
            except Exception as err:
                _LOGGER.warning("No se pudo obtener la dirección para %s: %s", self._car_name, err)
                self._address = "Dirección no disponible"

        ahora = dt_util.now().strftime("%d/%m/%Y %H:%M")
        driver_name = self._get_driver_friendly_name(self._last_driver)

        nuevo_registro = {
            "fecha": ahora,
            "conductor": driver_name,
            "direccion": self._address,
            "maps_url": self._maps_url,
            "lat": round(self._latitude, 6),
            "lon": round(self._longitude, 6),
            "fuente": self._address_source,
        }
        self._history.insert(0, nuevo_registro)
        self._history = self._history[:MAX_HISTORY]
        self.async_write_ha_state()
