---

### Parte 2: Temporizador de Zona Azul / Parquímetro

La forma más limpia y fiable de gestionar un parquímetro en Home Assistant es usar un **Ayudante de tipo Temporizador (`timer`)** junto con una automatización que avise **10 minutos antes** de que expire (y se cancele solo si vuelves a arrancar el coche antes de tiempo).

#### 1. Crear el ayudante `timer`
1. Ve a **Ajustes > Dispositivos y servicios > Ayudantes > Crear ayudante > Temporizador (`Timer`)**.
2. **Nombre:** `Parquímetro Coche 1` (creará `timer.parquimetro_coche_1`).
3. **Duración por defecto:** `02:00:00` (2 horas, aunque podrás iniciarlo con el tiempo que quieras).
4. Activa **Restaurar** (para que siga contando si reinicias Home Assistant).

#### 2. Automatización de aviso 10 minutos antes de caducar y cancelación al arrancar
Crea esta automatización en YAML:

```yaml
alias: Alerta de parquímetro (Zona Azul)
description: Avisa 10 minutos antes de que venza el ticket y cancela el temporizador si arrancas el coche
mode: restart
triggers:
  # Dispara cuando quedan exactamente 10 minutos (600 segundos)
  - trigger: state
    entity_id: timer.parquimetro_coche_1
    to: active
    id: iniciado

  # Dispara si el coche vuelve a ponerse en movimiento para cancelar el timer
  - trigger: state
    entity_id: device_tracker.coche_1
    attribute: estado
    to: "En movimiento"
    id: coche_en_marcha

variables:
  servicios_notificacion:
    device_tracker.movil_conductor_1: notify.mobile_app_movil_conductor_1
    device_tracker.movil_conductor_2: notify.mobile_app_movil_conductor_2
  ultimo_conductor: "{{ state_attr('device_tracker.coche_1', 'ultimo_conductor') }}"
  servicio_destino: "{{ servicios_notificacion.get(ultimo_conductor, 'notify.notify') }}"

actions:
  - choose:
      # Si arrancas el coche, cancela el parquímetro automáticamente
      - conditions:
          - condition: trigger
            id: coche_en_marcha
        sequence:
          - action: timer.cancel
            target:
              entity_id: timer.parquimetro_coche_1

      # Si se activa el parquímetro, espera hasta 10 minutos antes del fin
      - conditions:
          - condition: trigger
            id: iniciado
        sequence:
          - wait_template: >
              {% set fin = state_attr('timer.parquimetro_coche_1', 'finishes_at') %}
              {{ fin is not none and (as_timestamp(fin) - as_timestamp(now())) <= 600 }}
          - condition: state
            entity_id: timer.parquimetro_coche_1
            state: active
          - action: "{{ servicio_destino }}"
            data:
              title: "⏳ Parquímetro a punto de caducar"
              message: "Quedan menos de 10 minutos de estacionamiento regulado para el Coche 1."
              data:
                tag: "parquimetro_coche_1"
                importance: high