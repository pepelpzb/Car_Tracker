---

### Parte 2: Tarjeta Lovelace dinámica (Usuario activo + Historial)

Esta tarjeta `markdown` identifica automáticamente quién está mirando el panel mediante la variable nativa `user` de Home Assistant, busca el teléfono asociado a ese usuario y le muestra:
1. **Su distancia personal** en metros o kilómetros hasta cada coche.
2. **El estado y la calle actual** donde está aparcado.
3. **Un desplegable (`<details>`) con los últimos aparcamientos** y enlaces directos a Google Maps de cada uno.

Solo tienes que mapear los nombres de usuario de Home Assistant con sus `device_tracker` en las primeras líneas (`mapa_usuarios`):

```yaml
type: vertical-stack
cards:
  - type: map
    entities:
      - entity: device_tracker.coche_1
      - entity: device_tracker.coche_2
    default_zoom: 15
    hours_to_show: 0
    auto_fit: true

  - type: markdown
    title: 🚗 Coche 1
    content: >
      {% set coche = 'device_tracker.coche_1' %}
      {# Mapea el nombre de usuario de Home Assistant con el tracker de su móvil #}
      {% set mapa_usuarios = {
        'Nombre Usuario 1': 'device_tracker.movil_conductor_1',
        'Nombre Usuario 2': 'device_tracker.movil_conductor_2'
      } %}

      {% set mi_movil = mapa_usuarios.get(user, '') %}
      {% set distancias = state_attr(coche, 'distancias_conductores') or {} %}
      {% set mi_dist = distancias.get(mi_movil) %}

      {% set lat = state_attr(coche, 'latitude') %}
      {% set lon = state_attr(coche, 'longitude') %}
      {% set estado = state_attr(coche, 'estado') or 'Desconocido' %}
      {% set direccion = state_attr(coche, 'direccion') or 'Desconocida' %}
      {% set ultimo = state_attr(coche, 'ultimo_conductor') or 'Ninguno' %}
      {% set historial = state_attr(coche, 'historial_aparcamientos') or [] %}

      **Estado:** {{ '🟢 En movimiento' if estado == 'En movimiento' else '🅿️ Aparcado' }}  
      **Ubicación:** {{ direccion }}  
      {% if estado != 'En movimiento' and mi_dist is number %}
      **Tu distancia al coche:** {{ mi_dist ~ ' m' if mi_dist < 1000 else ((mi_dist / 1000) | round(2)) ~ ' km' }}  
      {% endif %}
      **Último conductor:** {{ state_attr(ultimo, 'friendly_name') if ultimo != 'Ninguno' else 'Ninguno' }}

      {% if lat and lon %}
      👉 **Abrir ruta en Google Maps**
      {% endif %}

      {% if historial | length > 0 %}
      <details>
      <summary>🕒 Ver historial de aparcamientos ({{ historial | length }})</summary>

      {% for item in historial %}
      - **{{ item.fecha }}** ({{ item.conductor }}): {{ item.direccion }}
      {% endfor %}
      </details>
      {% endif %}