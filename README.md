# 🚘 Car Tracker para Home Assistant

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
[![GitHub Release](https://img.shields.io/github/v/release/pepelpzb/Car_Tracker)](https://github.com/pepelpzb/Car_Tracker/releases)


Integración personalizada para **Home Assistant** que rastrea automáticamente dónde has aparcado tus vehículos usando la conexión **Bluetooth** o **Android Auto** de los teléfonos móviles de los conductores, sin necesidad de hardware GPS adicional en el coche.

---

## ✨ Características principales

* **Detección automática de conducción y aparcamiento:** Detecta qué conductor está usando el coche mediante la dirección MAC Bluetooth del vehículo y/o el sensor de Android Auto.
* **Multiconductor y multivehículo:** Soporta múltiples coches y varios conductores por vehículo.
* **Dirección exacta (Calle y número):** Obtiene la dirección directamente desde el sensor nativo *Ubicación geocodificada* del teléfono móvil del conductor (Google/Apple) y utiliza **OpenStreetMap Nominatim** como respaldo automático.
* **Distancia en tiempo real:** Calcula los metros de distancia entre cada conductor y el vehículo aparcado.
* **Historial de aparcamientos:** Guarda los últimos 10 aparcamientos con fecha, hora, conductor, dirección, fuente del dato y coordenadas.
* **Aparcamiento manual:** Servicio `car_tracker.park_here` para fijar manualmente la ubicación del coche desde el GPS de cualquier móvil (ideal si aparcas sin conectar el Bluetooth).
* **Persistencia tras reinicios:** Conserva la última ubicación, dirección e historial tras reiniciar Home Assistant.

---

## 📱 Requisitos previos en el móvil (App Companion)

Para cada conductor que vaya a utilizar la integración, activa los siguientes sensores en la aplicación oficial de **Home Assistant** en su teléfono (**Ajustes > Aplicación complementaria > Gestionar sensores**):

1. **Ubicación en segundo plano** (`device_tracker.tu_movil`).
2. **Conexión Bluetooth** (`sensor.tu_movil_bluetooth_connection`).
3. **Ubicación geocodificada** (`sensor.tu_movil_geocoded_location`) *(recomendado para obtener calle y número de portal exactos)*.
4. **Android Auto** (`binary_sensor.tu_movil_android_auto`) *(opcional)*.

---

## 🚀 Instalación

### Opción A: A través de HACS (Recomendado)
1. Abre **HACS** en tu Home Assistant.
2. Pulsa en los **tres puntos (⋮)** arriba a la derecha y selecciona **Repositorios personalizados**.
3. Añade la URL de este repositorio: `https://github.com/pepelpzb/Car_Tracker`
4. En categoría selecciona **Integración** y pulsa **Añadir**.
5. Busca **Car Tracker**, pulsa **Descargar** y reinicia Home Assistant.

### Opción B: Instalación manual
1. Descarga la última versión desde la sección [Releases](https://github.com/pepelpzb/Car_Tracker).
2. Copia la carpeta `custom_components/car_tracker` dentro de la carpeta `/config/custom_components/` de tu Home Assistant.
3. Reinicia Home Assistant.

---

## ⚙️ Configuración

1. Ve a **Ajustes > Dispositivos y servicios > Añadir integración**.
2. Busca **Car Tracker**.
3. Introduce el **nombre del coche** y su **dirección MAC Bluetooth** (`XX:XX:XX:XX:XX:XX`).
4. Selecciona las entidades del teléfono del primer conductor y marca la casilla si deseas añadir más conductores para ese mismo vehículo.

---

## 📊 Atributos de la entidad (`device_tracker`)

Cada vehículo configurado genera una entidad `device_tracker.<nombre_coche>` con los siguientes atributos:

| Atributo | Tipo | Descripción | Ejemplo |
| :--- | :--- | :--- | :--- |
| `latitude` | `float` | Latitud GPS de la última ubicación registrada del coche. | `28.96302` |
| `longitude` | `float` | Longitud GPS de la última ubicación registrada del coche. | `-13.54769` |
| `gps_accuracy` | `int` | Precisión en metros heredada del GPS del móvil del conductor. | `12` |
| `estado` | `string` | Estado actual del vehículo (`"En movimiento"` o `"Aparcado"`). | `"Aparcado"` |
| `conductor_actual` | `string` | Entidad `device_tracker` del conductor conectado actualmente, o `"Ninguno"` si está aparcado. | `"device_tracker.pixel_7"` |
| `ultimo_conductor` | `string` | Entidad `device_tracker` del último conductor que condujo o aparcó el coche. | `"device_tracker.pixel_7"` |
| `direccion` | `string` | Calle, número y localidad donde está aparcado el vehículo. | `"Calle Real 14, Arrecife"` |
| `fuente_direccion` | `string` | Origen de la dirección obtenida (`"Móvil"`, `"Nominatim"` o `"En movimiento..."`). | `"Móvil"` |
| `aparcado_desde` | `string` | Fecha y hora en formato ISO 8601 del momento en que se aparcó el vehículo. | `"2026-12-16T18:10:00+00:00"` |
| `distancias_conductores` | `dict` | Diccionario con la distancia en metros desde cada conductor configurado hasta el coche. | `{"device_tracker.pixel_7": 45}` |
| `historial_aparcamientos` | `list` | Lista con los últimos 10 aparcamientos (`fecha`, `conductor`, `direccion`, `fuente`, `lat`, `lon`). | `[{"fecha": "16/12/2026 18:10", ...}]` |
| `mac_bluetooth` | `string` | Dirección MAC Bluetooth del vehículo configurada en la integración. | `"00:11:22:33:44:55"` |

---

## 🛠️ Servicios disponibles

| Servicio | Descripción | Parámetros |
| :--- | :--- | :--- |
| `car_tracker.park_here` | Fija manualmente la ubicación del coche en las coordenadas actuales de un móvil. | `entity_id` (coche), `tracker_entity_id` (móvil) |
| `car_tracker.clear_history` | Vacía el historial de aparcamientos del vehículo. | `entity_id` (coche) |

---

## 🎨 Ejemplo de tarjeta para el Panel (Lovelace)

Puedes mostrar la ubicación, botones de navegación directa a Google Maps / Waze, botón de aparcamiento manual e historial desplegable usando tarjetas **Mushroom** y **Map**:

```yaml
type: vertical-stack
cards:
  - type: custom:mushroom-template-card
    primary: "{{ state_attr('device_tracker.fiat_panda', 'friendly_name') }}"
    secondary: >-
      {{ state_attr('device_tracker.fiat_panda', 'estado') }} ·
      {{ state_attr('device_tracker.fiat_panda', 'direccion') }}
    icon: mdi:car
    icon_color: >-
      {{ 'orange' if state_attr('device_tracker.fiat_panda', 'estado') == 'En movimiento' else 'blue' }}
    entity: device_tracker.fiat_panda

  - type: map
    entities:
      - entity: device_tracker.fiat_panda
    default_zoom: 16
    aspect_ratio: "16:9"

  - type: horizontal-stack
    cards:
      - type: custom:mushroom-template-card
        primary: Google Maps
        icon: mdi:google-maps
        icon_color: green
        layout: vertical
        tap_action:
          action: url
          url_path: >-
            https://www.google.com/maps/search/?api=1&query={{ state_attr('device_tracker.fiat_panda', 'latitude') }},{{ state_attr('device_tracker.fiat_panda', 'longitude') }}	

      - type: custom:mushroom-template-card
        primary: Aparcar aquí
        icon: mdi:map-marker-plus
        icon_color: amber
        layout: vertical
        tap_action:
          action: perform-action
          perform_action: car_tracker.park_here
          target:
            entity_id: device_tracker.fiat_panda
          data:
            tracker_entity_id: device_tracker.movil_conductor_1
          confirmation:
            text: ¿Fijar la ubicación del coche en tu posición actual?
```

---

## 📄 Licencia

Este proyecto se distribuye bajo la licencia **MIT**. Consulta el archivo [LICENSE](LICENSE) para más detalles.
