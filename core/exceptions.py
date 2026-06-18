"""Excepciones de dominio para la plataforma VISA."""


class TfgVisaError(Exception):
    """Excepción base del proyecto."""


class VisaConnectionError(TfgVisaError):
    """Error al conectar con un recurso VISA."""


class VisaCommunicationError(TfgVisaError):
    """Error de comunicación SCPI/VISA."""


class ConfigurationError(TfgVisaError):
    """Error de carga o guardado de configuración."""
