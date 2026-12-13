# 🚘 Car Tracker para Home Assistant

Integración personalizada para rastrear múltiples coches y fijar automáticamente su punto de aparcamiento usando el GPS, Bluetooth y Android Auto de los teléfonos móviles de uno o varios conductores.

## Características
- **Soporte multi-coche y multi-conductor:** Configura cada vehículo con su dirección MAC Bluetooth y asígnale tantos conductores como necesites.
- **Detección inteligente:** Copia las coordenadas GPS del conductor activo mientras está conectado por Bluetooth o Android Auto.
- **Aparcamiento automático:** Al desconectarse del coche, congela las últimas coordenadas en el mapa.
- **Persistencia:** Mantiene la última ubicación guardada tras reiniciar Home Assistant.

## Requisitos previos (App Companion)
En el teléfono de cada conductor (**Ajustes > Aplicación complementaria > Gestionar sensores**), activa:
1. **Conexión Bluetooth** (`sensor.tu_movil_bluetooth_connection`)
2. **Android Auto** (`binary_sensor.tu_movil_android_auto`) *(Opcional)*
3. **Ubicación en segundo plano** (Alta precisión)

## Instalación vía HACS
1. Abre **HACS > Integraciones**.
2. Pulsa el menú de los tres puntos (arriba a la derecha) y selecciona **Repositorios personalizados**.
3. Pega la URL de este repositorio y selecciona la categoría **Integración**.
4. Descarga **Car Tracker** y reinicia Home Assistant.

## Configuración
1. Ve a **Ajustes > Dispositivos y servicios > Añadir integración**.
2. Busca **Car Tracker**.
3. Introduce el nombre del coche y su dirección MAC Bluetooth (`XX:XX:XX:XX:XX:XX`).
4. Selecciona las entidades del primer conductor y marca *"¿Añadir otro conductor para este coche?"* si lo usan más personas.
