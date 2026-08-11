# ArbitrajeIntegral/engine/decision_engine.py
from config import BINANCE_P2P_COMMISSION_RATE, MIN_SPREAD_GOLDEN_RULE
import statistics

class DecisionEngine:
    def __init__(self, inventory_manager=None):
        self.inventory_manager = inventory_manager

    def detect_trend(self, price_history):
        """
        Detecta la tendencia basada en una lista de precios recientes.
        Retorna: 'alcista', 'bajista' o 'lateral'
        """
        if not price_history or len(price_history) < 3:
            return "lateral"
        
        avg_recent = sum(price_history[-3:]) / 3
        avg_older = sum(price_history[:-3]) / len(price_history[:-3]) if len(price_history) > 3 else price_history[0]
        
        diff_pct = (avg_recent - avg_older) / avg_older
        
        if diff_pct > 0.005: # > 0.5%
            return "alcista"
        elif diff_pct < -0.005: # < -0.5%
            return "bajista"
        return "lateral"

    def calculate_net_roi(self, buy_price, sell_price, amount_usdt=100.0, is_taker=True):
        """
        Calcula el ROI neto real. 
        Si is_taker=True, las comisiones suelen ser 0% en Binance P2P.
        Si is_taker=False (Maker), se aplica la tasa de comisión de config.
        """
        fee_rate = 0.0 if is_taker else BINANCE_P2P_COMMISSION_RATE
        
        comision_compra_ars = amount_usdt * fee_rate * buy_price
        costo_total_ars = (buy_price * amount_usdt) + comision_compra_ars

        comision_venta_ars = amount_usdt * fee_rate * sell_price
        venta_neta_ars = (sell_price * amount_usdt) - comision_venta_ars

        profit_ars = venta_neta_ars - costo_total_ars
        roi_pct = (profit_ars / costo_total_ars) * 100 if costo_total_ars > 0 else 0.0
        
        return {
            "profit_ars": round(profit_ars, 2),
            "roi_pct": round(roi_pct, 3),
            "costo_total_ars": round(costo_total_ars, 2),
            "venta_neta_ars": round(venta_neta_ars, 2),
            "comision_total_ars": round(comision_compra_ars + comision_venta_ars, 2),
            "fee_buy_ars": round(comision_compra_ars, 2),
            "fee_sell_ars": round(comision_venta_ars, 2)
        }

    def get_all_opportunities(self, unified_state, amount_usdt=100.0) -> list:
        """
        Encuentra todas las oportunidades de arbitraje TAKER, MAKER, FUTURO y PESCA.
        
        LOGICA DEL PROYECTO:
        - buy_ads (Anuncios de Compra): Donde nosotros COMPRAMOS (Taker).
        - sell_ads (Anuncios de Venta): Donde nosotros VENDEMOS (Taker).
        """
        opportunities = []
        exchanges = list(unified_state.keys())
        DELTA_COMPETENCIA = 0.10

        # Obtener stock para estrategias MAKER/FUTURO
        stock = self.inventory_manager.get_stock() if self.inventory_manager else {}
        total_usdt = 0
        for p_data in stock.values():
            if isinstance(p_data, dict):
                total_usdt += p_data.get("USDT", 0)

        for buy_ex in exchanges:
            # Según requerimiento del usuario: Anuncios Compra = Donde Taker COMPRA
            buy_ads = unified_state[buy_ex].get("buy_ads", [])   
            sell_ads = unified_state[buy_ex].get("sell_ads", []) 
            
            if not buy_ads or not sell_ads: continue
            
            top1_comprador = buy_ads[0] # Al que le compramos (Taker Buy)
            top1_vendedor = sell_ads[0]  # Al que le vendemos (Taker Sell)

            # Usar historial real si existe
            price_history = unified_state[buy_ex].get("price_history", [])
            trend = self.detect_trend(price_history) if price_history else "lateral"

            for sell_ex in exchanges:
                dest_buy_ads = unified_state[sell_ex].get("buy_ads", [])
                dest_sell_ads = unified_state[sell_ex].get("sell_ads", [])
                
                if not dest_buy_ads or not dest_sell_ads: continue
                
                dest_top1_comprador = dest_buy_ads[0]
                dest_top1_vendedor = dest_sell_ads[0] # Donde vendemos según lógica usuario

                # 1. TAKER DIRECTO
                # Compramos en buy_ex (buy_ads) y vendemos en sell_ex (sell_ads)
                p_compra_taker = top1_comprador["price"]
                p_venta_taker = dest_top1_vendedor["price"]
                
                res_taker = self.calculate_net_roi(p_compra_taker, p_venta_taker, amount_usdt)
                
                if p_venta_taker > p_compra_taker:
                    opportunities.append({
                        "type": "TAKER",
                        "buy_exchange": buy_ex,
                        "sell_exchange": sell_ex,
                        "buy_price": p_compra_taker,
                        "sell_price": p_venta_taker,
                        "best_buy_ad": dest_top1_vendedor, # A quién le vendemos
                        "best_sell_ad": top1_comprador,   # A quién le compramos
                        "spread_bruto": round(p_venta_taker - p_compra_taker, 2),
                        "profit_ars": res_taker["profit_ars"],
                        "roi_pct": res_taker["roi_pct"],
                        "status_label": "Taker OK" if res_taker["roi_pct"] >= 0.2 else "Taker Neutro",
                        "color": "success" if res_taker["roi_pct"] >= 0.2 else "warning"
                    })

                # 2. TAKER FUTURO (BAJISTA)
                if trend == "bajista":
                    p_compra_futuro = top1_comprador["price"]
                    p_venta_objetivo = p_compra_futuro + 10.0
                    opportunities.append({
                        "type": "FUTURO_BAJISTA",
                        "buy_exchange": buy_ex,
                        "sell_exchange": buy_ex,
                        "buy_price": p_compra_futuro,
                        "sell_price": p_venta_objetivo,
                        "sugerencia": f"Tendencia bajista: Comprar YA a {p_compra_futuro} y publicar VENTA a {p_venta_objetivo} (Pesca +10)",
                        "color": "info"
                    })

                # 3. TAKER FUTURO (ALCISTA)
                if trend == "alcista" and total_usdt > 1000:
                    # Vender en anuncios de venta (donde nosotros vendemos) en profundidad
                    p_venta_alcista = sell_ads[min(15, len(sell_ads)-1)]["price"] - 0.50
                    opportunities.append({
                        "type": "FUTURO_ALCISTA",
                        "buy_exchange": buy_ex,
                        "sell_exchange": buy_ex,
                        "buy_price": 0,
                        "sell_price": p_venta_alcista,
                        "sugerencia": f"Tendencia alcista + Stock {total_usdt}: Vender en profundidad a {p_venta_alcista} para recomprar abajo.",
                        "color": "primary"
                    })

                # 4. MAKER PESCA
                if not opportunities or (opportunities and opportunities[0].get("roi_pct", 0) < 0.2):
                    cpp = 1000.0
                    p_compra_pesca = top1_comprador["price"] - 5.0
                    p_venta_pesca = dest_top1_vendedor["price"] + 5.0
                    
                    if p_compra_pesca < cpp * 0.98:
                        opportunities.append({
                            "type": "MAKER_PESCA",
                            "buy_exchange": buy_ex,
                            "sell_exchange": sell_ex,
                            "buy_price": p_compra_pesca,
                            "sell_price": p_venta_pesca,
                            "sugerencia": f"Sin oportunidades claras. CPP: {cpp}. Sugerido Pesca Profunda Compra: {p_compra_pesca}",
                            "color": "secondary"
                        })

        opportunities.sort(key=lambda x: x.get("roi_pct", -100), reverse=True)
        return opportunities
