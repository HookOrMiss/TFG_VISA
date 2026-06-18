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

## Estado actual y siguientes pasos

Incluye stubs limpios para automatización y drivers genéricos por tipo.
En próximas iteraciones se pueden añadir:

- Drivers SCPI por fabricante/modelo.
- Secuencias reales de barrido y adquisición.
- Exportación de medidas en tiempo real.
- Soporte Ethernet y multiinstrumento sincronizado.
