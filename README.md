# TFG VISA Platform

Base modular para un TFG de automatización y control de instrumentos de laboratorio mediante VISA + SCPI en Python.

## Objetivo de esta versión

Esta primera versión implementa una base profesional y extensible para:

- Detectar recursos VISA (o mocks si no hay hardware/backend).
- Mostrar recursos en GUI (Tkinter).
- Conectar a un recurso y consultar `*IDN?`.
- Inferir tipo de instrumento (`power_supply`, `multimeter`, `function_generator`, `oscilloscope`, `unknown`).
- Mostrar acciones genéricas según tipo (stubs).
- Mantener configuración en JSON.
- Registrar logs en panel GUI y en fichero.

## Estructura

```text
tfg_visa_platform/
├── app.py
├── requirements.txt
├── README.md
├── config/
│   └── instruments.json
├── core/
│   ├── __init__.py
│   ├── config_manager.py
│   ├── exceptions.py
│   ├── logger.py
│   ├── utils.py
│   └── visa_manager.py
├── instruments/
│   ├── __init__.py
│   ├── base_instrument.py
│   ├── function_generator.py
│   ├── multimeter.py
│   ├── oscilloscope.py
│   └── power_supply.py
├── automation/
│   ├── __init__.py
│   ├── experiment_controller.py
│   ├── sequences.py
│   └── sweep_runner.py
├── data/
│   ├── __init__.py
│   ├── csv_logger.py
│   └── session_manager.py
├── gui/
│   ├── __init__.py
│   ├── automation_panel.py
│   ├── instrument_panel.py
│   ├── log_panel.py
│   ├── main_window.py
│   └── settings_panel.py
└── tests/
    ├── __init__.py
    ├── test_mock_instruments.py
    └── test_sequences.py
```

## Requisitos

- Python 3.11+
- Backend VISA instalado (NI-VISA o equivalente) para hardware real.
  - Si no hay backend/hardware, la app usa recursos mock para desarrollo.

## Instalación

```bash
cd c:\Users\aleja\Desktop\TFG\tfg_visa_platform
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Ejecución

```bash
cd c:\Users\aleja\Desktop\TFG\tfg_visa_platform
python app.py
```

## Flujo básico

1. Pulsa **Escanear recursos VISA**.
2. Selecciona un recurso de la lista.
3. Pulsa **Conectar y consultar *IDN?***.
4. Revisa identificación, tipo inferido y logs.

## Configuración

Archivo: `config/instruments.json`

Parámetros principales:

- `export_dir`: carpeta de exportación de datos CSV.
- `log_level`: nivel de logs (`DEBUG`, `INFO`, ...).
- `visa_timeout_ms`: timeout VISA en ms.
- `use_mock_when_no_visa`: habilita fallback mock.

## Manual de usuario

Esta sección resume el uso básico de la aplicación desde el punto de vista del usuario final. La plataforma permite detectar instrumentos compatibles con VISA/SCPI, identificarlos, realizar acciones manuales y ejecutar rutinas de automatización desde una interfaz gráfica.

### 1. Puesta en marcha

1. Instala las dependencias indicadas en la sección de instalación.
2. Si se van a usar instrumentos reales, asegúrate de tener instalado un backend VISA compatible, por ejemplo NI-VISA, y de que los equipos estén conectados por USB, LAN/GPIB o el bus correspondiente.
3. Ejecuta la aplicación con:

```bash
python app.py
```

Al abrirse la ventana principal aparece la vista **Inicio**, desde la que se gestiona la detección y selección de instrumentos.

### 2. Detección e identificación de instrumentos

1. En la vista **Inicio**, pulsa **Escanear dispositivos**.
2. La aplicación consultará los recursos disponibles en el backend VISA y mostrará los instrumentos detectados en la lista de recursos.
3. Selecciona un recurso VISA de la lista.
4. Pulsa **Identificar** para enviar la consulta `*IDN?` al equipo.
5. La interfaz mostrará:
   - Dirección VISA del instrumento.
   - Estado de conexión.
   - Respuesta `*IDN?`.
   - Tipo de instrumento inferido.

Los tipos contemplados por la aplicación son fuente de alimentación, multímetro, generador de funciones, osciloscopio, SMU o instrumento desconocido.

### 3. Control de un instrumento

Una vez identificado un instrumento, pulsa **Abrir instrumento** o accede a la pestaña **Instrumento**. Esta vista se divide en dos bloques:

- **Control manual del instrumento**: permite enviar acciones directas al equipo conectado.
- **Automatización específica del instrumento**: permite configurar y lanzar secuencias de medida o barrido.

Según el tipo de instrumento identificado, se habilitan controles específicos:

- **Fuente de alimentación**: ajuste de tensión, límite de corriente, activación/desactivación de salida y lectura de tensión/corriente.
- **SMU**: configuración de fuente de tensión/corriente, límites de protección, activación de salida y medidas eléctricas.
- **Osciloscopio**: autoscale, run, stop, single y medidas como frecuencia, Vpp, Vrms, offset o valor medio.
- **Generador de funciones**: selección de canal, forma de onda, frecuencia, amplitud, offset, fase, carga de salida y activación/desactivación de salida.
- **Multímetro**: medidas de tensión DC, corriente DC y resistencia.

El panel **Estado y resultado** informa de la operación realizada o de posibles errores.

### 4. Automatización y exportación de datos

En la parte derecha de la vista **Instrumento** se encuentran las rutinas automáticas disponibles para cada equipo. El usuario introduce los parámetros de la secuencia y pulsa el botón de ejecución correspondiente.

Los resultados se guardan en la carpeta configurada como directorio de exportación, por defecto:

```text
data/exports
```

La carpeta puede modificarse desde la vista **Ajustes**.

### 5. Control manual dual

La opción **Control dual** permite manejar manualmente dos instrumentos de forma simultánea desde una misma pantalla. Para utilizarla:

1. Escanea los dispositivos desde **Inicio**.
2. Identifica el primer instrumento.
3. Pulsa **Control dual**.
4. Selecciona e identifica el segundo instrumento en la ventana emergente.
5. La aplicación abrirá una vista con dos bloques, **Instrumento A** e **Instrumento B**, cada uno con sus propios controles manuales.

Esta vista está pensada para operaciones manuales coordinadas. La automatización avanzada se mantiene en la vista de instrumento individual.

### 6. Ajustes de la aplicación

Desde la pestaña **Ajustes** se pueden modificar los parámetros principales:

- **Carpeta de exportación de datos**: ubicación donde se guardan los ficheros generados.
- **Timeout VISA**: tiempo máximo de espera para comunicaciones con instrumentos.
- **Forzar modo mock**: permite usar instrumentos simulados aunque exista un backend VISA real.
- **Nivel de log**: controla el nivel de detalle de los mensajes registrados.

Tras modificar los valores, pulsa **Guardar ajustes** para aplicar la configuración.

### 7. Logs y diagnóstico

La parte inferior de la ventana muestra un panel de logs con información sobre escaneos, conexiones, identificación de instrumentos, acciones manuales, automatizaciones y errores. Además, la aplicación puede generar logs en la carpeta `logs/`.

Si un instrumento no aparece o no responde, se recomienda comprobar:

- Que el equipo está encendido y correctamente conectado.
- Que el backend VISA está instalado y reconoce el dispositivo.
- Que la dirección VISA seleccionada corresponde al instrumento deseado.
- Que el timeout configurado es suficiente.
- Que no hay otro programa utilizando el mismo recurso.

### 8. Uso sin hardware real

Para pruebas, demostraciones o desarrollo sin instrumentos físicos, puede activarse el modo mock desde **Ajustes** marcando **Forzar modo mock aunque exista VISA real**. En este modo la aplicación trabaja con recursos simulados definidos en la configuración, permitiendo probar la interfaz y el flujo de uso sin depender del laboratorio.

## Estado actual y siguientes pasos

Incluye stubs limpios para automatización y drivers genéricos por tipo.
En próximas iteraciones se pueden añadir:

- Drivers SCPI por fabricante/modelo.
- Secuencias reales de barrido y adquisición.
- Exportación de medidas en tiempo real.
- Soporte Ethernet y multiinstrumento sincronizado.
