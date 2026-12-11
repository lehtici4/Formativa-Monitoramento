# Formativa de Monitoramento

Atividade da disciplina de DevSecOps (PUCPR, abril de 2026). O professor deu uma API em FastAPI que simula uma loja de peças de computador. Ela ficava lenta e falhava sem explicação, e os únicos "logs" eram uns `print()` soltos. A ideia era instrumentar a API com base nos Four Golden Signals e depois usar o log pra descobrir o que estava acontecendo.

Depois, numa aula de testes de segurança, adicionei uma pipeline com SAST (Semgrep) e SCA (FOSSA) neste mesmo repositório.

## O que cada sinal virou no código

| Sinal | Como medi |
|---|---|
| Latência | `time.perf_counter()` no começo e no fim de cada endpoint. Passou de 1000 ms, o log sai como `WARNING` |
| Erros | Produto inexistente gera `ERROR` com o nome que veio na requisição. Qualquer exceção não prevista cai num `except` que loga o stack trace com `logger.exception` e devolve 500 |
| Tráfego | Cada pedido aceito registra `total_pedidos` |
| Saturação | CPU e memória do momento (`psutil`) em cada linha de log |

O log vai pro console e pro arquivo `api_telemetria.log` (FileHandler), no formato `asctime - levelname - message`.

## Rodando

```bash
pip install -r requirements.txt
uvicorn api:API --port 8000
# em outro terminal
python client.py
```

O `client.py` dispara 50 GETs e 50 POSTs em paralelo. Alguns POSTs pedem produtos que não existem ("mouse" e "GPU") de propósito.

## Análise do log

Rodei uma vez e o resultado está em [`logs/exemplo_api_telemetria.log`](logs/exemplo_api_telemetria.log).

**Evidência**

```bash
$ wc -l logs/exemplo_api_telemetria.log
101
$ grep -c ERROR logs/exemplo_api_telemetria.log
6
$ grep -c WARNING logs/exemplo_api_telemetria.log
49
$ grep WARNING logs/exemplo_api_telemetria.log | awk '{print $6}' | sort | uniq -c
     30 GET
     19 POST
$ grep -o "produto_inexistente='[^']*'" logs/exemplo_api_telemetria.log | sort | uniq -c
      3 produto_inexistente='GPU'
      3 produto_inexistente='mouse'
```

Quase metade das requisições passou de 1 segundo. Os 6 erros foram todos 400 por produto que não existe, nenhum 500.

**Eventos.** Os erros não coincidem com os picos de latência e aparecem espalhados pelo minuto inteiro. Também não tem nenhum momento em que tudo fica lento junto: um POST de 1300 ms aparece colado com outro de 0 ms.

**Hipótese.** Se a lentidão fosse carga, a CPU e a memória deveriam subir junto com a latência. Não sobem: a CPU fica entre 0% e 1% e a memória parada em 5,6% durante todo o teste. Então a API não está saturada, ela está *esperando* alguma coisa. Olhando o código, é o `simula_latencia()`, que faz um `sleep` aleatório de até 2 s no GET e 1,5 s no POST, como se fosse uma chamada lenta a um banco ou serviço externo. Fazendo a conta, a chance de passar de 1 s é de mais ou menos 50% no GET e 37% no POST, o que bate com o que apareceu no log (59% e 43%, numa amostra pequena).

Os erros são outra história: o problema é a entrada, não o servidor. O cliente escolhe "mouse" e "GPU", que não estão no catálogo.

**Validação / mitigação**

- `GET /produtos` devolve um catálogo que não muda. Um cache em memória (ou um `Cache-Control` na resposta) tira esse endpoint da lista de lentos, e ele é justamente o que mais gerou WARNING.
- Pra dependência lenta de verdade, o certo seria colocar timeout na chamada externa e logar à parte quando ele estoura, pra não confundir "lento" com "travado".
- No POST, validar o produto antes do `sleep`. Hoje a API espera até 1,5 s só pra responder que o produto não existe.

## Pipeline de segurança

`.github/workflows/security.yml` roda em todo push e PR:

1. **SAST com Semgrep**, usando a regra própria em `.semgrep/rules.yml`, que proíbe `print()` em vez de logging. Na primeira versão ela pegou os `print()` do próprio `client.py`, então troquei o cliente pra `logging` também.
2. **SCA com FOSSA**, que analisa as dependências do `requirements.txt`. Só roda se o secret `FOSSA_API_KEY` estiver configurado.
