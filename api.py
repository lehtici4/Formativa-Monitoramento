import time
import logging
from logging import StreamHandler, FileHandler, Formatter
from random import randint
from time import sleep

import psutil
from fastapi import FastAPI, status, Response

# limite (em ms) a partir do qual um pedido conta como lento
LIMITE_LATENCIA_MS = 1000

# ---------- logging ----------
logger = logging.getLogger("API_Monitoramento")
logger.setLevel(logging.INFO)

formatter = Formatter("%(asctime)s - %(levelname)s - %(message)s")

file_handler = FileHandler("api_telemetria.log", encoding="utf-8")
file_handler.setFormatter(formatter)
stream_handler = StreamHandler()
stream_handler.setFormatter(formatter)

logger.addHandler(file_handler)
logger.addHandler(stream_handler)

API = FastAPI()

PRODUTOS = {
    "NVIDIA RTX 4090": {"categoria": "GPU", "preco": 12500.00},
    "Intel Core i9-14900K": {"categoria": "CPU", "preco": 4200.00},
    "AMD Ryzen 7 7800X3D": {"categoria": "CPU", "preco": 2800.00},
    "ASUS ROG Strix Z790-E": {"categoria": "Placa-mãe", "preco": 3500.00},
    "Corsair Vengeance RGB 32GB DDR5": {"categoria": "RAM", "preco": 1100.00},
    "Samsung 990 Pro 2TB NVMe": {"categoria": "Armazenamento", "preco": 1400.00},
    "Corsair RM1000x 1000W": {"categoria": "Fonte", "preco": 1200.00},
    "Lian Li PC-O11 Dynamic": {"categoria": "Gabinete", "preco": 1300.00},
    "NZXT Kraken Elite 360": {"categoria": "Cooler", "preco": 1800.00},
    "Logitech G Pro X Superlight": {"categoria": "Periférico", "preco": 800.00},
    "Razer BlackWidow V4 Pro": {"categoria": "Periférico", "preco": 1500.00},
    "Seagate IronWolf 8TB HDD": {"categoria": "Armazenamento", "preco": 1200.00},
    "Gigabyte B650 AORUS Elite": {"categoria": "Placa-mãe", "preco": 1800.00},
    "Noctua NH-D15": {"categoria": "Cooler", "preco": 750.00},
    "Crucial P3 1TB M.2": {"categoria": "Armazenamento", "preco": 450.00},
    "Kingston FURY Beast 16GB DDR4": {"categoria": "RAM", "preco": 350.00},
    "EVGA SuperNOVA 750 G6": {"categoria": "Fonte", "preco": 850.00},
    "AMD Radeon RX 7900 XTX": {"categoria": "GPU", "preco": 7200.00},
    "MSI MAG B550 Tomahawk": {"categoria": "Placa-mãe", "preco": 1100.00},
    "Western Digital Black 4TB": {"categoria": "Armazenamento", "preco": 900.00},
    "Arctic MX-6 (Pasta Térmica)": {"categoria": "Acessório", "preco": 60.00},
    "Be Quiet! Silent Wings 4": {"categoria": "Cooler", "preco": 180.00},
    "TP-Link Archer TX3000E Wi-Fi 6": {"categoria": "Rede", "preco": 380.00},
    "DeepCool AK620": {"categoria": "Cooler", "preco": 400.00},
    "Cooler Master TD500 Mesh": {"categoria": "Gabinete", "preco": 650.00},
}

PEDIDOS = []


def simula_latencia(tempo_min: int, tempo_max: int) -> float:
    t = randint(tempo_min, tempo_max) / 10
    sleep(t)
    return t


def uso_recursos() -> str:
    # saturação: quanto de CPU e memória a máquina estava usando nesse momento
    return f"cpu={psutil.cpu_percent()}% mem={psutil.virtual_memory().percent}%"


def registra_latencia(endpoint: str, inicio: float, detalhe: str = "") -> None:
    # latência: tempo total do endpoint em ms. passou do limite vira WARNING
    ms = (time.perf_counter() - inicio) * 1000
    msg = f"{endpoint} {detalhe} latencia={ms:.0f}ms {uso_recursos()}".replace("  ", " ")
    if ms > LIMITE_LATENCIA_MS:
        logger.warning(msg)
    else:
        logger.info(msg)


@API.get("/produtos")
def produtos():
    inicio = time.perf_counter()
    simula_latencia(0, 20)
    registra_latencia("GET /produtos", inicio)
    return PRODUTOS


@API.post("/produtos", status_code=status.HTTP_201_CREATED)
def pedido(nome_produto: str, response: Response):
    inicio = time.perf_counter()
    try:
        simula_latencia(0, 15)

        # erro de cliente: produto que não existe no catálogo
        if nome_produto not in PRODUTOS:
            response.status_code = status.HTTP_400_BAD_REQUEST
            logger.error(f"POST /produtos produto_inexistente='{nome_produto}' status=400")
            return {"status": "Produto não existe"}

        PEDIDOS.append(PRODUTOS[nome_produto])
        # tráfego: total de pedidos aceitos até agora
        registra_latencia("POST /produtos", inicio, f"produto='{nome_produto}' total_pedidos={len(PEDIDOS)}")
        return {"status": "Pedido realizado com sucesso"}

    except Exception:
        # erro de aplicação: qualquer coisa que não foi prevista acima
        logger.exception("POST /produtos erro_interno status=500")
        response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return {"status": "Erro interno"}


@API.get("/pedidos", status_code=status.HTTP_200_OK)
def listar_pedidos():
    inicio = time.perf_counter()
    simula_latencia(0, 10)
    registra_latencia("GET /pedidos", inicio, f"total_pedidos={len(PEDIDOS)}")
    return PEDIDOS
