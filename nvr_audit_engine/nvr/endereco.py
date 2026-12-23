"""Endereço HTTP de um NVR, igual para a auditoria, o print e o inventário de firmware."""

from urllib.parse import urlsplit


def montar_url_base(endereco: str, esquema: str = "http", porta: int | None = None) -> str:
    """Aceita 'ip', 'ip:porta' ou 'https://host[:porta]' e devolve 'esquema://host[:porta]'."""
    endereco = endereco.strip()
    if "://" in endereco:
        partes = urlsplit(endereco)
        esquema = partes.scheme
    else:
        partes = urlsplit(f"//{endereco}")
    if not partes.hostname:
        raise ValueError(f"Endereço inválido: {endereco!r}")
    porta_final = partes.port or porta
    return f"{esquema}://{partes.hostname}" + (f":{porta_final}" if porta_final else "")
