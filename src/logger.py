import logging
import os
from pathlib import Path

from dotenv import load_dotenv

NOME_LOGGER = "pedidos"


def configurar_logger() -> logging.Logger:
 
    load_dotenv()
    logger = logging.getLogger(NOME_LOGGER)
    if logger.handlers:  # evita duplicar handlers se for chamado duas vezes
        return logger
    nivel = os.getenv("LOG_LEVEL", "INFO").upper()
    logger.setLevel(getattr(logging, nivel, logging.INFO))
    pasta = Path(os.getenv("LOG_DIR", "logs"))
    pasta.mkdir(exist_ok=True)
    handler = logging.FileHandler(pasta / "execucao.log", encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(handler)
    logger.propagate = False
    return logger