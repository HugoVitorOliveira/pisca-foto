from pathlib import Path

from pisca_foto.config import Config, load_config, create_default_config


def test_creates_default_file_when_missing(tmp_path):
    cfg_path = tmp_path / "config.ini"
    cfg = load_config(cfg_path)
    assert cfg_path.exists()
    assert cfg == Config(
        pasta_imagens="imagens",
        intervalo_min_seg=300,
        intervalo_max_seg=1800,
        duracao_flash_ms=200,
        iniciar_ativo=True,
        ajuste="fit",
    )


def test_reads_valid_values(tmp_path):
    cfg_path = tmp_path / "config.ini"
    cfg_path.write_text(
        "[pisca]\n"
        "pasta_imagens = fotos\n"
        "intervalo_min_seg = 10\n"
        "intervalo_max_seg = 20\n"
        "duracao_flash_ms = 150\n"
        "iniciar_ativo = false\n"
        "ajuste = center\n",
        encoding="utf-8",
    )
    cfg = load_config(cfg_path)
    assert cfg.pasta_imagens == "fotos"
    assert cfg.intervalo_min_seg == 10
    assert cfg.intervalo_max_seg == 20
    assert cfg.duracao_flash_ms == 150
    assert cfg.iniciar_ativo is False
    assert cfg.ajuste == "center"


def test_swaps_inverted_interval(tmp_path):
    cfg_path = tmp_path / "config.ini"
    cfg_path.write_text(
        "[pisca]\nintervalo_min_seg = 900\nintervalo_max_seg = 60\n",
        encoding="utf-8",
    )
    cfg = load_config(cfg_path)
    assert cfg.intervalo_min_seg == 60
    assert cfg.intervalo_max_seg == 900


def test_invalid_values_fall_back_to_defaults(tmp_path):
    cfg_path = tmp_path / "config.ini"
    cfg_path.write_text(
        "[pisca]\n"
        "intervalo_min_seg = abc\n"
        "duracao_flash_ms = -5\n"
        "ajuste = warp\n",
        encoding="utf-8",
    )
    cfg = load_config(cfg_path)
    assert cfg.intervalo_min_seg == 300
    assert cfg.duracao_flash_ms == 200
    assert cfg.ajuste == "fit"
