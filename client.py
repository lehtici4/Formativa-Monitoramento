import logging
from random import choice
from threading import Thread

from requests import get, post

# o semgrep do projeto barra print(), então o cliente também usa logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
log = logging.getLogger("cliente")


def testa_produtos_get(addr: str):
    for _ in range(50):
        req = get(f"http://{addr}/produtos")
        log.info("GET %s", req.status_code)


def testa_produtos_post(addr: str, todos_produtos: dict):
    for _ in range(50):
        produto = choice([*todos_produtos.keys(), "mouse", "GPU"])
        req = post(url=f"http://{addr}/produtos", params={"nome_produto": produto})
        log.info("POST %s", req.status_code)


def main():
    addr = "localhost:8000"
    todos_produtos = get(f"http://{addr}/produtos").json()

    t1 = Thread(target=testa_produtos_get, args=(addr,))
    t2 = Thread(target=testa_produtos_post, args=(addr, todos_produtos))

    t1.start()
    t2.start()

    t1.join()
    t2.join()
    log.info("Fim!")


if __name__ == "__main__":
    main()
