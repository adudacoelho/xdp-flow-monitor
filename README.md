# xdp-flow-monitor

Protótipo de monitoramento de rede e mitigação de DDoS com eBPF/XDP e XGBoost. O projeto é uma reprodução adaptada dos experimentos de Chen et al. (2024). Consulte as adaptações e limitações em [Reprodução do artigo](REPRODUCAO.md).

## Como o sistema funciona

```mermaid
flowchart LR
    A["Pacotes recebidos"] --> B["Programa eBPF/XDP"]
    B -->|Eventos| C["Agregação em janelas"]
    C -->|Características do fluxo| D["Daemon XGBoost"]
    D -->|Classificação de ataque| E["Atualização da lista de bloqueio"]
    E -->|IPs bloqueados| B
```

| Componente | Código usado pelos roteiros atuais |
|---|---|
| Coleta e filtragem no kernel | [flow_monitor.bpf.c](xdp-flow-monitor-main/flow_monitor.bpf.c) |
| Leitura de eventos e comunicação com o classificador | [main.c](xdp-flow-monitor-main/main.c) |
| Cálculo das características em janelas | [window.c](xdp-flow-monitor-main/window.c) |
| Classificação durante a execução | [ml_daemon.py](xdp-flow-monitor-main/ml_daemon.py) |
| Treinamento do XGBoost | [train_model.py](xdp-flow-monitor-main/train_model.py) |
| Avaliação offline dos classificadores | [evaluate_models.py](xdp-flow-monitor-main/evaluate_models.py) |

## Treinamento e execução

- [Guia de treinamento e execução](GUIA-TREINAMENTO-E-EXECUCAO.md) reúne as instruções que estavam no README, incluindo os comandos para VM.
- [Preparação do servidor](testes/testes-chen/PREPARANDOSERVIDOR.md) descreve o laboratório Docker/Containerlab. A [topologia](lab/) e o [guia para obter resultados](testes/testes-chen/OBTENDORESULTADOS.md) complementam os roteiros.

## Experimentos e resultados

| Etapa | Roteiro | Resultados |
|---|---|---|
| 4A — Ambiente experimental | [Ambiente](testes/testes-chen/4A-ambiente-experimental.md) | Descrição do ambiente no roteiro |
| 4B — Coleta com eBPF | [Execução](testes/testes-chen/4B-coleta-ebpf.md) | [Comparação](docs/testes-chen/tabelas-4b/comparacao.md) |
| 4C — Filtragem com XDP | [Execução](testes/testes-chen/4C-filtragem-xdp.md) | [Comparação](docs/testes-chen/tabelas-4c/comparacao.md) |
| 4D — Classificação offline | [Execução](testes/testes-chen/4D-classificacao.md) | [Comparação](docs/testes-chen/tabelas-4d/comparacao.md) |
| 4E — Sistema completo | [Execução](testes/testes-chen/4E-sistema-completo.md) | [Comparação](docs/testes-chen/tabelas-4e/comparacao.md) |

Em 4D, os oito modelos acertaram todos os exemplos da partição de teste do CSV sintético. A avaliação confirma o funcionamento do pipeline offline nesse conjunto. O desempenho em capturas reais permanece em aberto.

## Material complementar

- [Apresentação](docs/apresentacao/) contém os materiais visuais do projeto.
- [Diagnósticos](testes/diagnostico/README.md) reúne investigações de contagem, janelas e coleta.
- [Experimentos anteriores](testes/) inclui rodadas em `letra-b/`, `letra-c/`, `letra-c-variantes/` e `letra-e/`.
