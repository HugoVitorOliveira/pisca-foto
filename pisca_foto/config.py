"""Load and validate the pisca-foto INI configuration."""

from __future__ import annotations

import configparser
import logging
from dataclasses import dataclass
from pathlib import Path

log = logging.getLogger("pisca_foto")

SECTION = "pisca"

DEFAULTS = {
    "pasta_imagens": "imagens",
    "intervalo_min_seg": "300",
    "intervalo_max_seg": "1800",
    "duracao_flash_ms": "200",
    "iniciar_ativo": "true",
    "ajuste": "fit",
}

VALID_AJUSTE = {"fit", "stretch", "center"}

DEFAULT_INI = """\
[pisca]
pasta_imagens     = imagens
intervalo_min_seg = 300      ; 5 min
intervalo_max_seg = 1800     ; 30 min
duracao_flash_ms  = 200      ; tempo que a imagem fica na tela
iniciar_ativo     = true     ; comeca em ON ou OFF
ajuste            = fit      ; fit (mantem proporcao) | stretch | center
"""


@dataclass
class Config:
    pasta_imagens: str
    intervalo_min_seg: int
    intervalo_max_seg: int
    duracao_flash_ms: int
    iniciar_ativo: bool
    ajuste: str


def create_default_config(path: Path) -> None:
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(DEFAULT_INI, encoding="utf-8")


def _int_field(parser, key: str, minimum: int = 1) -> int:
    raw = parser.get(SECTION, key, fallback=DEFAULTS[key])
    default = int(DEFAULTS[key])
    try:
        value = int(str(raw).strip())
    except (TypeError, ValueError):
        log.warning("config: valor invalido para %s=%r, usando %d", key, raw, default)
        return default
    if value < minimum:
        log.warning("config: %s=%d abaixo do minimo, usando %d", key, value, default)
        return default
    return value


def load_config(path: Path) -> Config:
    create_default_config(path)
    parser = configparser.ConfigParser(inline_comment_prefixes=(";", "#"))
    try:
        parser.read(path, encoding="utf-8")
    except configparser.Error as exc:
        log.warning("config: falha ao ler %s (%s), usando defaults", path, exc)
        parser = configparser.ConfigParser()
    if not parser.has_section(SECTION):
        parser.add_section(SECTION)

    pasta = parser.get(SECTION, "pasta_imagens", fallback=DEFAULTS["pasta_imagens"]).strip()
    min_seg = _int_field(parser, "intervalo_min_seg")
    max_seg = _int_field(parser, "intervalo_max_seg")
    if min_seg > max_seg:
        log.warning("config: intervalo min>max, invertendo (%d,%d)", min_seg, max_seg)
        min_seg, max_seg = max_seg, min_seg
    duracao = _int_field(parser, "duracao_flash_ms")

    ativo_raw = parser.get(SECTION, "iniciar_ativo", fallback=DEFAULTS["iniciar_ativo"])
    iniciar_ativo = str(ativo_raw).strip().lower() in {"true", "1", "yes", "on", "sim"}

    ajuste = parser.get(SECTION, "ajuste", fallback=DEFAULTS["ajuste"]).strip().lower()
    if ajuste not in VALID_AJUSTE:
        log.warning("config: ajuste invalido %r, usando 'fit'", ajuste)
        ajuste = "fit"

    return Config(
        pasta_imagens=pasta or DEFAULTS["pasta_imagens"],
        intervalo_min_seg=min_seg,
        intervalo_max_seg=max_seg,
        duracao_flash_ms=duracao,
        iniciar_ativo=iniciar_ativo,
        ajuste=ajuste,
    )
