# Contexto del Proyecto: ArbitrajeIntegral

Este documento define el dominio, el propósito y los conceptos clave del proyecto ArbitrajeIntegral.

## Propósito
ArbitrajeIntegral es un sistema automatizado (bot) diseñado para identificar y ejecutar oportunidades de arbitraje P2P en mercados de criptomonedas (actualmente enfocado en Binance, Bybit y OKX).

## Glosario de Dominio

- **Taker**: Usuario que toma una orden existente del libro de anuncios. 
- **Maker (Anunciante)**: Usuario que publica su propio anuncio para que otros lo tomen.
- **Spread**: Diferencia entre el precio de venta y el precio de compra.
- **ROI (Retorno de Inversión)**: Rentabilidad neta tras descontar comisiones.
- **Pesca (Deep Fishing)**: Estrategia de colocar anuncios a precios alejados del Top 1 para maximizar el spread, esperando a ser tomado por un Taker.
- **Regla de Oro**: Spread mínimo requerido para considerar una operación como viable (definido en `config.py`).
- **CPP (Costo Promedio Ponderado)**: El costo medio de adquisición del inventario actual.

## Arquitectura de un Vistazo

- **Scrapers**: Módulos que extraen datos en tiempo real de las APIs de los exchanges.
- **Engine (Motor de Decisiones)**: Lógica que procesa los datos y sugiere las mejores rutas de arbitraje.
- **Portfolio**: Gestión de saldos (stock) y registro histórico de movimientos.
- **Dashboard**: Interfaz web (FastAPI) para monitoreo y control manual.

## Tecnologías Clave

- **Python 3.10+**: Lenguaje base.
- **FastAPI**: Servidor web y API.
- **BigQuery**: Almacenamiento histórico de datos de mercado.
- **LiteLLM**: Orquestación de modelos de IA para auditoría y veredictos.
