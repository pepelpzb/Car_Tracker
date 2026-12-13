---

### Parte 2: Tarjeta visual con Mushroom Cards

Este diseño combina:
1. **Tarjeta principal `mushroom-template-card`:** Cambia de icono y color dinámicamente (**verde** si está en movimiento, **azul** si está aparcado), muestra la calle y tu distancia personal en tiempo real, y abre **Google Maps** con un toque (`tap_action`).
2. **Botón de limpieza (`mushroom-template-card`):** Aparece con un icono de papelera que permite vaciar el historial con un toque (incluye diálogo de confirmación para evitar borrados accidentales).
3. **Desplegable `markdown`:** Muestra los últimos 10 aparcamientos con enlaces individuales.

```yaml
type: vertical-stack
cards:
  # 1. Mapa superior
  - type: map
    entities:
      - entity: device_tracker.coche_1
      - entity: device_tracker.coche_2
    default_zoom: 15
    hours_to_show: 0
    auto_fit: true

  # 2. Tarjeta Mushroom dinámica para el Coche 1
  - type: horizontal-stack
    cards:

      - type: custom:mushroom-template-card
        entity: device_tracker.coche_1
        primary: "{{ state_attr(entity, 'friendly_name') }}"
        secondary: >
          {% set mapa_usuarios = {
            'Nombre Usuario 1': 'device_tracker.movil_conductor_1',
            'Nombre Usuario 2': 'device_tracker.movil_conductor_2'
          } %}
          {% set mi_movil = mapa_usuarios.get(user, '') %}
          {% set distancias = state_attr(entity, 'distancias_conductores') or {} %}
          {% set mi_dist = distancias.get(mi_movil) %}
          {% set estado = state_attr(entity, 'estado') %}
          {% set direccion = state_attr(entity, 'direccion') or 'Desconocida' %}
          {% set desde = state_attr(entity, 'aparcado_desde') %}

          {% if estado == 'En movimiento' %}
            En movimiento · {{ direccion }}
          {% else %}
            {% set tiempo_txt = '' %}
            {% if desde %}
              {% set seg = (as_timestamp(now()) - as_timestamp(desde)) | int %}
              {% set dias = seg // 86400 %}
              {% set horas = (seg % 86400) // 3600 %}
              {% set mins = (seg % 3600) // 60 %}
              {% if dias > 0 %}
                {% set tiempo_txt = 'Hace ' ~ dias ~ ' d ' ~ horas ~ ' h' %}
              {% elif horas > 0 %}
                {% set tiempo_txt = 'Hace ' ~ horas ~ ' h ' ~ mins ~ ' min' %}
              {% else %}
                {% set tiempo_txt = 'Hace ' ~ mins ~ ' min' %}
              {% endif %}
            {% endif %}

            {{ direccion }}
            {% if tiempo_txt %}⏱️ {{ tiempo_txt }}{% endif %}{% if mi_dist is number %} · 📍 {{ mi_dist ~ ' m' if mi_dist < 1000 else ((mi_dist / 1000) | round(2)) ~ ' km' }}{% endif %}
          {% endif %}
        icon: >
          {{ 'mdi:car-arrow-right' if state_attr(entity, 'estado') == 'En movimiento' else 'mdi:car-brake-parking' }}
        icon_color: >
          {{ 'green' if state_attr(entity, 'estado') == 'En movimiento' else 'blue' }}
        badge_icon: >
          {{ 'mdi:steering' if state_attr(entity, 'estado') == 'En movimiento' else '' }}
        badge_color: green
        multiline_secondary: true
        tap_action:
          action: url
          url_path: >
            https://www.google.com/maps/search/?api=1&query={{ state_attr(entity, 'latitude') }},{{ state_attr(entity, 'longitude') }}
        hold_action:
          action: more-info          

      # Botón compacto para vaciar el historial de este coche
      - type: custom:mushroom-template-card
        entity: device_tracker.coche_1
        icon: mdi:delete-sweep
        icon_color: red
        layout: vertical
        tap_action:
          action: call-service
          service: car_tracker.clear_history
          target:
            entity_id: device_tracker.coche_1
          confirmation:
            text: ¿Seguro que quieres borrar todo el historial de aparcamientos de este coche?

  # 3. Desplegable con el historial del Coche 1
  - type: markdown
    content: >
      {% set historial = state_attr('device_tracker.coche_1', 'historial_aparcamientos') or [] %}
      {% if historial | length > 0 %}
      <details>
      <summary>🕒 Historial de aparcamientos ({{ historial | length }})</summary>

      {% for item in historial %}
      - **{{ item.fecha }}** ({{ item.conductor }}): {{ item.direccion }}
      {% endfor %}
      </details>
      {% else %}
      *Sin registros en el historial de aparcamientos.*
      {% endif %}