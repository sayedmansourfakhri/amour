import logging

logging.basicConfig(
    filename="amour.log",
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger("amour")
