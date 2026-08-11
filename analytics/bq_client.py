# ArbitrajeIntegral/analytics/bq_client.py
from google.cloud import bigquery
from datetime import datetime
import os
from utils.logger import get_logger

logger = get_logger(__name__)

class BigQueryManager:
    """
    Gestiona la inserción de datos en Google BigQuery.
    Requiere GOOGLE_APPLICATION_CREDENTIALS en el entorno.
    """
    def __init__(self, dataset_id="mi_primer_dataset", table_id="historico_anuncios"):
        try:
            self.client = bigquery.Client()
            self.dataset_id = dataset_id
            self.table_id = table_id
            # Path completo: proyecto.dataset.tabla
            self.full_table_path = f"{self.client.project}.{dataset_id}.{table_id}"
            self.active = True
        except Exception as e:
            logger.warning("No se pudo inicializar BigQuery (¿Faltan credenciales?): %s", e)
            self.active = False

    def log_market_data(self, spread, best_buy, best_sell, source="Binance"):
        """
        Prepara e inserta una fila con los precios detectados.
        """
        if not self.active:
            return

        row = {
            "timestamp": datetime.now().isoformat(),
            "source": source,
            "spread": float(spread),
            "best_buy": float(best_buy),
            "best_sell": float(best_sell)
        }

        try:
            errors = self.client.insert_rows_json(self.full_table_path, [row])
            if errors == []:
                logger.debug("Fila insertada en %s", self.table_id)
            else:
                logger.error("BQ insert errors: %s", errors)
        except Exception as e:
            logger.error("BQ fallo al enviar: %s", e)
