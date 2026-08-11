# ArbitrajeIntegral/test_ai_simulation.py
import asyncio
import os
import json
import random
import litellm
from dotenv import load_dotenv

load_dotenv()

def generate_random_market_data():
    """Genera datos de mercado aleatorios para la simulación."""
    exchanges = ["Binance", "Bybit", "OKX"]
    platforms = ["Mercado Pago", "Lemon Cash", "Ualá", "Transferencia Bancaria"]
    
    opportunities = []
    for _ in range(3):
        buy_ex = random.choice(exchanges)
        sell_ex = random.choice(exchanges)
        buy_price = random.uniform(1450, 1500)
        sell_price = buy_price + random.uniform(-5, 15)
        spread = sell_price - buy_price
        roi = (spread / buy_price) * 100
        
        opportunities.append({
            "type": "TAKER",
            "buy_exchange": buy_ex,
            "sell_exchange": sell_ex,
            "buy_price": round(buy_price, 2),
            "sell_price": round(sell_price, 2),
            "spread_bruto": round(spread, 2),
            "roi_pct": round(roi, 3)
        })
    
    stock = {
        "Mercado Pago": {"ARS": random.uniform(5000, 200000), "USDT": random.uniform(0, 500)},
        "Lemon Cash": {"ARS": random.uniform(0, 50000), "USDT": random.uniform(10, 1000)},
        "Binance": {"USDT": random.uniform(100, 5000)}
    }
    
    return {
        "stock": stock,
        "opportunities": sorted(opportunities, key=lambda x: x["roi_pct"], reverse=True)
    }

async def get_simulated_verdict(provider="gemini"):
    """Simula el endpoint /api/ai_verdict del servidor."""
    data = generate_random_market_data()
    
    system_instruction = """
    ESTABLECER ROL: Eres "ArbitrajeIntegral-Core". Tu misión es auditar el mercado P2P.
    REGLAS: Spread neto > $10.80 ARS para EJECUTAR, sino sugerir PESCA.
    RESPUESTA REQUERIDA (JSON PURO):
    {
      "estado": "PESCA | EJECUTAR | STAY",
      "sugerencia_compra": { "precio": 0.00, "exchange": "NombreExchange" },
      "sugerencia_venta": { "precio": 0.00, "exchange": "NombreExchange" },
      "spread_neto": 0.00,
      "sintesis": "Explicación breve"
    }
    """
    
    user_prompt = f"DATOS ACTUALES:\nSaldos: {json.dumps(data['stock'])}\nOportunidades: {json.dumps(data['opportunities'])}"
    
    DMR_BASE = "http://127.0.0.1:12434/v1"

    model_map = {
        "gemini": "gemini/gemini-1.5-flash-latest",
        "nvidia": "nvidia_nim/meta/llama-3.1-8b-instruct",
        "deepseek": "openai/docker.io/ai/deepseek-v4-flash-safetensors:latest",
        "qwen": "openai/docker.io/ai/qwen3.6:latest",
        "gemma": "openai/docker.io/ai/gemma4:latest",
        "nomic": "openai/docker.io/ai/nomic-embed-text-v2-moe:latest"
    }
    
    model_name = model_map.get(provider, "gemini/gemini-1.5-flash")
    print(f"\n--- Probando proveedor: {provider} (Modelo: {model_name}) ---")
    
    kwargs = {
        "model": model_name,
        "messages": [
            {"role": "system", "content": system_instruction},
            {"role": "user", "content": user_prompt}
        ],
        "response_format": {"type": "json_object"},
        "timeout": 120
    }

    if "gemini" in model_name:
        kwargs["api_key"] = os.getenv("GEMINI_API_KEY")
    elif "nvidia" in model_name:
        kwargs["api_key"] = os.getenv("NVIDIA_NIM_API_KEY")
    elif model_name.startswith("openai/"):
        kwargs["api_base"] = DMR_BASE
        kwargs["api_key"] = "none"

    try:
        response = await asyncio.to_thread(litellm.completion, **kwargs)
        res_content = response.choices[0].message.content
        print(f"[OK] Respuesta recibida:\n{res_content}")
        return json.loads(res_content)
    except Exception as e:
        print(f"[ERROR] Falló {provider}: {e}")
        return None

async def main():
    print("INICIANDO SIMULACIÓN DE MODELOS AI...")
    
    # Probar Gemini si hay clave
    if os.getenv("GEMINI_API_KEY"):
        await get_simulated_verdict("gemini")
    else:
        print("\n[SKIP] Gemini: Falta GEMINI_API_KEY")

    # Probar NVIDIA si hay clave
    if os.getenv("NVIDIA_NIM_API_KEY"):
        await get_simulated_verdict("nvidia")
    else:
        print("\n[SKIP] NVIDIA: Falta NVIDIA_NIM_API_KEY")

    print("\n--- SIMULACIÓN FINALIZADA ---")

if __name__ == "__main__":
    asyncio.run(main())
