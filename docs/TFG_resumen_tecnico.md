# Resumen técnico del proyecto TFG VISA Platform

## 1. Propósito del proyecto

Este proyecto implementa una plataforma de escritorio en Python para automatización y control de instrumentos de laboratorio mediante VISA y comandos SCPI. La idea principal es disponer de una base modular, mantenible y extensible que permita:

- detectar instrumentos conectados,
- identificarlos automáticamente,
- asignarles un driver adecuado,
- manejarlos desde una GUI,
- ejecutar automatizaciones sencillas,
- y exportar resultados a CSV.

La aplicación está pensada como base de TFG, por lo que prioriza una arquitectura clara y una evolución incremental sobre una implementación cerrada o excesivamente específica.

---

## 2. Estado actual: qué está hecho

Actualmente el proyecto ya dispone de:

- arquitectura modular por capas,
- GUI funcional en Tkinter/ttk,
- configuración persistente en JSON,
- sistema de logs en fichero y panel visual,
- backend VISA real con fallback mock,
- clasificación por `*IDN?`,
- drivers concretos reales para varios instrumentos,
- control manual por tipo de instrumento,
- automatizaciones monoinstrumento,
- exportación CSV organizada,
- y tests automáticos.

En otras palabras, ya no se trata de un prototipo trivial, sino de una base software sólida para seguir creciendo durante el TFG.

---

## 3. Arquitectura general

La aplicación sigue una separación de responsabilidades bastante clara:

### 3.1. Capa `core`

Contiene infraestructura transversal:

- `core/visa_manager.py`: encapsula el acceso a PyVISA o al backend mock.
- `core/config_manager.py`: carga y guarda configuración JSON.
- `core/logger.py`: inicializa logging.
- `core/exceptions.py`: define excepciones de dominio.
- `core/utils.py`: funciones utilitarias, especialmente la clasificación de instrumentos por IDN.

Esta capa no depende de la GUI y sirve como base técnica común.

### 3.2. Capa `instruments`

Contiene la lógica específica de instrumentación:

- `base_instrument.py`: wrapper base sobre una sesión VISA/SCPI.
- clases base por tipo: `power_supply.py`, `smu.py`, `oscilloscope.py`, etc.
- `driver_factory.py`: decide qué driver concreto usar a partir del `*IDN?`.
- drivers concretos reales:
  - `keithley_2280s.py`
  - `keithley_2450_smu.py`
  - `keysight_2000x_oscilloscope.py`

La idea es que la aplicación no trabaje directamente contra SCPI crudo siempre, sino que primero intente crear un objeto de más alto nivel adaptado al instrumento real.

### 3.3. Capa `gui`

Contiene la interfaz gráfica y los presenters:

- `main_window.py`: coordinación principal.
- `home_view.py`: detección, selección e identificación de recursos.
- `instrument_view.py`: vista dinámica según el tipo de instrumento detectado.
- `settings_view.py`: ajustes.
- `log_panel.py`: visualización de logs.

Además, se usan presenters para desacoplar la lógica de la GUI:

- `instrument_manual_presenter.py`
- `instrument_automation_presenter.py`

Esto evita mezclar demasiada lógica de instrumentación dentro de los widgets de Tkinter.

### 3.4. Capa `automation`

Contiene las automatizaciones reutilizables:

- `sequences.py`: define configuraciones, protocolos y secuencias.
- `sweep_runner.py`: ejecuta secuencias y prepara rutas CSV.
- `experiment_controller.py`: actúa como puente entre GUI y automatización.

### 3.5. Capa `data`

Se encarga de la persistencia de datos:

- `csv_logger.py`: exportación CSV y construcción de rutas.
- `session_manager.py`: base preparada para futuras ampliaciones.

### 3.6. Capa `tests`

Incluye pruebas unitarias y de integración ligera sobre:

- clasificación por IDN,
- fallback mock,
- drivers concretos,
- secuencias de automatización,
- y estructura CSV generada.

---

## 4. Flujo principal de la aplicación

El flujo funcional actual es el siguiente:

1. El usuario escanea recursos VISA.
2. `VisaManager` devuelve recursos reales o mock.
3. El usuario selecciona uno y conecta.
4. La aplicación consulta `*IDN?`.
5. `core.utils.classify_instrument_type()` infiere el tipo general.
6. `InstrumentDriverFactory` intenta resolver un driver concreto.
7. La GUI muestra un panel manual y de automatización en función del tipo.
8. Si existe driver real, se usa.
9. Si no existe, los presenters pueden seguir trabajando con la sesión o con un mock compatible.

Este flujo es importante porque demuestra que la aplicación ya soporta una evolución incremental muy natural: primero se reconoce el instrumento y luego, si hay soporte específico, se activa el comportamiento real avanzado.

---

## 5. Sistema de detección y backend VISA

### Archivo clave: `core/visa_manager.py`

Este archivo encapsula toda la interacción con PyVISA.

Funciones principales:

- inicializar el backend VISA real si está disponible,
- usar un backend mock si no lo está,
- listar recursos,
- abrir una sesión,
- realizar queries,
- cerrar sesiones.

Esto es importante porque permite desarrollar y probar gran parte del software sin depender siempre del hardware real del laboratorio.

### Fallback mock

Cuando no existe backend VISA o el usuario ha configurado el uso de mocks, la aplicación puede trabajar con recursos simulados definidos en `config/instruments.json`.

Eso permite:

- probar la GUI,
- validar el flujo de trabajo,
- desarrollar automatizaciones,
- y depurar exportación/logging.

---

## 6. Configuración y persistencia

### Archivo clave: `config/instruments.json`

Aquí se guardan parámetros como:

- carpeta de exportación,
- nivel de logs,
- timeout VISA,
- uso de backend mock,
- recursos mock disponibles.

### Archivo clave: `core/config_manager.py`

Gestiona la lectura y escritura del JSON de configuración. Esto permite que los cambios hechos desde la vista de ajustes se mantengan entre ejecuciones.

---

## 7. Instrumentos soportados actualmente

## 7.1. Fuente programable Keithley 2280S-60-3

### Archivo: `instruments/keithley_2280s.py`

Se trata como `power_supply`.

Métodos implementados:

- `identify()`
- `set_voltage(volts)`
- `set_current_limit(amps)`
- `output_on()`
- `output_off()`
- `measure_voltage()`
- `measure_current()`

Comandos SCPI usados, de forma prudente:

- `VOLT <valor>`
- `CURR <valor>`
- `OUTP ON/OFF`
- `MEAS:VOLT?`
- `MEAS:CURR?`

Hay comentarios indicando qué comandos convendría validar exactamente en laboratorio.

---

## 7.2. Keithley 2450 SourceMeter como SMU

### Archivos:

- `instruments/smu.py`
- `instruments/keithley_2450_smu.py`

Se ha introducido un tipo nuevo de instrumento:

- `smu`

Esto es arquitectónicamente importante, porque evita tratar la SMU como una fuente genérica o como otro instrumento que no corresponde.

Métodos implementados:

- `identify()`
- `reset()`
- `set_source_voltage(volts)`
- `set_source_current(amps)`
- `set_current_limit(amps)`
- `set_voltage_limit(volts)`
- `measure_voltage()`
- `measure_current()`
- `output_on()`
- `output_off()`

Comandos SCPI usados de forma prudente:

- `SOUR:FUNC VOLT`
- `SOUR:VOLT <valor>`
- `SOUR:FUNC CURR`
- `SOUR:CURR <valor>`
- `SENS:CURR:PROT <valor>`
- `SENS:VOLT:PROT <valor>`
- `MEAS:VOLT?`
- `MEAS:CURR?`
- `OUTP ON/OFF`

Esto da una base suficiente para source/measure básica, sin intentar cubrir toda la complejidad del 2450.

---

## 7.3. Osciloscopio Keysight / Agilent InfiniiVision 2000 X-Series

### Archivos:

- `instruments/oscilloscope.py`
- `instruments/keysight_2000x_oscilloscope.py`

Se trata explícitamente como `oscilloscope`.

Métodos implementados:

- `identify()`
- `autoscale()`
- `run()`
- `stop()`
- `single()`
- `measure_frequency(channel)`
- `measure_vpp(channel)`
- `measure_vrms(channel)`
- `measure_mean(channel)`
- `get_error()`

Comandos SCPI razonables usados:

- `:AUToscale`
- `:RUN`
- `:STOP`
- `:SINGle`
- `:MEASure:SOURce CHANnelN`
- `:MEASure:FREQuency?`
- `:MEASure:VPP?`
- `:MEASure:VRMS?`
- `:MEASure:VAVerage?`
- `:SYSTem:ERRor?`

No se ha implementado todavía la captura completa de forma de onda ni gráficas en vivo, lo cual está bien porque eso supone una fase posterior de mayor complejidad.

---

## 8. Factoría de drivers concretos

### Archivo: `instruments/driver_factory.py`

Este archivo decide qué driver concreto instanciar en función del `*IDN?`.

Actualmente resuelve:

- `Keithley 2280S` → `Keithley2280SPowerSupply`
- `Keithley 2450` → `Keithley2450SMU`
- `Keysight/Agilent 2000 X` → `Keysight2000XOscilloscope`

Si no hay coincidencia, devuelve `None`, y la aplicación sigue funcionando sin romperse.

Este enfoque es muy adecuado para el TFG porque permite integrar hardware real modelo a modelo sin reescribir la arquitectura.

---

## 9. Clasificación por IDN

### Archivo: `core/utils.py`

La función `classify_instrument_type(idn)` traduce una cadena `*IDN?` a un tipo funcional:

- `power_supply`
- `multimeter`
- `function_generator`
- `smu`
- `oscilloscope`
- `unknown`

Punto importante: ya no se clasifica “Keithley” de forma genérica como multímetro, sino que se hace una diferenciación más correcta según modelo.

---

## 10. GUI: qué hace cada vista

## 10.1. `gui/main_window.py`

Es el centro de coordinación de la aplicación.

Responsabilidades:

- crear `VisaManager`, `ExperimentController` y presenters,
- construir las vistas,
- gestionar navegación,
- mantener estado actual del instrumento conectado,
- conectar la identificación con la factoría de drivers,
- pasar el contexto a presenters.

Variables importantes:

- `current_session`
- `current_instrument`
- `current_resource`
- `current_idn`
- `current_type`

Es decir, aquí vive el “estado global” de la aplicación.

## 10.2. `gui/home_view.py`

Se usa para:

- escanear recursos,
- seleccionar uno,
- conectar,
- identificar,
- ver la información resumida del recurso.

Es la puerta de entrada al flujo de usuario.

## 10.3. `gui/instrument_view.py`

Es la vista más importante desde el punto de vista funcional.

Construye dinámicamente un panel distinto según el tipo:

- `power_supply`
- `smu`
- `oscilloscope`
- `multimeter`
- `function_generator`

Para cada tipo muestra dos bloques:

- control manual,
- automatización específica.

Actualmente ya incluye paneles específicos para fuente, SMU y osciloscopio, que son los tres casos más importantes del TFG en este momento.

## 10.4. `gui/settings_view.py`

Permite modificar:

- carpeta de exportación,
- timeout VISA,
- uso de backend mock.

## 10.5. `gui/log_panel.py`

Muestra en la GUI los mensajes del logger. Esto es muy útil para depuración y para demostrar visualmente el flujo interno de la app durante la defensa.

---

## 11. Presenters: por qué son importantes

## 11.1. `gui/instrument_manual_presenter.py`

Encapsula operaciones manuales sin meter lógica en los widgets.

Hace varias cosas:

- valida payloads,
- ejecuta operaciones en hilo para no bloquear GUI,
- resuelve si usar driver real, sesión o mock,
- devuelve mensajes amigables a la vista,
- controla errores y logs.

Actualmente soporta:

- fuente,
- multímetro,
- SMU,
- osciloscopio,
- generador.

## 11.2. `gui/instrument_automation_presenter.py`

Hace algo similar para automatizaciones:

- construye config objects,
- selecciona la automatización adecuada,
- resuelve instrumento real o mock,
- ejecuta en background,
- y reporta resultados/errores.

---

## 12. Automatización: qué hay implementado

### Archivo clave: `automation/sequences.py`

Aquí están las secuencias principales.

### 12.1. Fuente

`VoltageSweepSequence`

Hace un barrido de tensión y registra:

- paso,
- timestamp,
- tensión programada,
- tensión medida,
- corriente medida.

### 12.2. SMU

`SmuVoltageSweepSequence`

Hace un barrido de source voltage con current limit y registra:

- paso,
- timestamp,
- tensión aplicada,
- tensión medida,
- corriente medida.

### 12.3. Multímetro

`PeriodicMeasurementSequence`

Mide periódicamente en modo:

- `voltage_dc`
- `current_dc`
- `resistance`

### 12.4. Generador

`FrequencySweepSequence`

Hace un barrido de frecuencia y registra parámetros configurados.

### 12.5. Osciloscopio

`OscilloscopeMeasurementSequence`

Permite adquirir medidas periódicas de:

- frecuencia,
- Vpp,
- Vrms,
- media,

para un canal concreto.

Registra en CSV:

- `sample`
- `timestamp`
- `channel`
- `measurement_type`
- `value`

---

## 13. Exportación CSV

### Archivo clave: `data/csv_logger.py`

Esta parte está especialmente bien resuelta para una base de TFG.

Incluye:

- `CsvDataLogger`: escribe filas con cabeceras explícitas,
- `CsvPathBuilder`: organiza carpetas y nombres.

Características:

- normalización de columnas,
- soporte UTF-8 BOM para Excel,
- subcarpetas por tipo/secuencia,
- nombres automáticos con timestamp,
- persistencia consistente para análisis posterior.

Ejemplos de carpetas:

- `power_supply/voltage_sweep/`
- `smu/voltage_sweep/`
- `multimeter/periodic_measurement/`
- `function_generator/frequency_sweep/`
- `oscilloscope/periodic_measurement/`

---

## 14. Mocks: por qué son importantes en este proyecto

La aplicación puede trabajar sin hardware real gracias a:

- recursos mock VISA,
- presenters con fallback,
- mocks por tipo de instrumento,
- secuencias que aceptan cualquier objeto compatible con el protocolo esperado.

Esto es muy útil porque te permite:

- desarrollar fuera del laboratorio,
- probar flujos completos,
- preparar la defensa sin depender del banco real,
- validar exportación y automatización.

---

## 15. Tests: qué validan ahora

### `tests/test_mock_instruments.py`

Valida:

- clasificación básica por IDN,
- fallback mock de VISA.

### `tests/test_sequences.py`

Valida:

- secuencias base de fuente, multímetro y generador,
- cabeceras CSV,
- naming y subcarpetas.

### `tests/test_smu_sequences.py`

Valida:

- secuencia SMU,
- columnas CSV esperadas.

### `tests/test_oscilloscope_sequences.py`

Valida:

- secuencia periódica del osciloscopio,
- columnas CSV esperadas.

### `tests/test_instrument_drivers.py`

Valida:

- clasificación por IDN de drivers reales,
- resolución de factoría,
- comandos básicos de drivers simulados:
  - Keithley 2280S,
  - Keithley 2450,
  - Keysight 2000 X.

Esto te da una base bastante buena para justificar que el software no solo está implementado, sino también verificado a un nivel razonable para el TFG.

---

## 16. Qué no está hecho todavía

Aunque el proyecto ha avanzado mucho, hay varios puntos dejados de forma deliberada para fases posteriores:

- captura completa de waveform del osciloscopio,
- gráficas en vivo,
- sincronización multiinstrumento,
- soporte Ethernet avanzado,
- drivers mucho más profundos por equipo,
- gestión avanzada de estados internos,
- secuencias experimentales complejas,
- análisis de datos dentro de la GUI.

Esto es coherente con la estrategia de trabajo seguida: construir primero una base sólida y luego ampliar capacidades.

---

## 17. Valoración técnica del estado actual

Desde un punto de vista de arquitectura de software, el estado actual es bueno porque:

- separa GUI, instrumentación, automatización y persistencia,
- permite evolución incremental por instrumento real,
- mantiene compatibilidad sin hardware,
- usa clases base y drivers concretos de forma razonable,
- evita acoplar toda la app a comandos SCPI directos,
- y ya soporta varios casos de uso reales.

Desde un punto de vista de TFG, esto te permite defender:

- decisiones de diseño modular,
- desarrollo incremental orientado a laboratorio,
- desacoplamiento entre hardware y software,
- uso de mocks para validar sin depender del banco físico,
- y preparación del software para ampliaciones futuras.

---

## 18. Ideas para explicarlo en la defensa

Una forma clara de contarlo sería:

1. **Problema**: controlar instrumentos de laboratorio heterogéneos mediante VISA.
2. **Objetivo**: crear una plataforma común, extensible y mantenible.
3. **Decisión clave**: separar transporte VISA, drivers concretos, GUI y automatización.
4. **Resultado**: aplicación capaz de detectar instrumentos, clasificarlos, asignar drivers reales y ejecutar medidas/automatizaciones simples.
5. **Validación**: uso de mocks, tests unitarios y primeras integraciones reales con hardware representativo.
6. **Ampliación futura**: waveform, gráficas, sincronización multiinstrumento, Ethernet y nuevos drivers.

---

## 19. Conclusión

El proyecto ya dispone de una base técnica sólida para continuar el TFG con garantías. En este punto ya se ha conseguido:

- una arquitectura modular defendible,
- una GUI funcional,
- soporte VISA real y mock,
- integración real incremental de tres instrumentos relevantes,
- automatización básica,
- exportación de datos,
- y validación por tests.

Eso significa que el proyecto ya tiene suficiente entidad para ser explicado, defendido y ampliado con más detalle experimental en las siguientes fases.
