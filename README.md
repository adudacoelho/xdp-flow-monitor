<p align="center">
  <img src="docs/imagens/Logo%20xdp-flow-monitor%20com%20tra%C3%A7os%20curtos.png" alt="xdp-flow-monitor" width="420">
</p>

<p align="center">
  <strong>Monitoramento de fluxos com eBPF, classificação com XGBoost e filtragem com XDP.</strong>
</p>

<p align="center">
  <a href="#o-que-é-o-xdp-flow-monitor">Visão geral</a> ·
  <a href="#primeiros-passos">Primeiros passos</a> ·
  <a href="#arquitetura-do-software">Arquitetura</a> ·
  <a href="#documentação">Documentação</a> ·
  <a href="#experimentos-e-resultados">Resultados</a> ·
  <a href="#considerações">Considerações</a>
</p>

## O que é o xdp-flow-monitor?

O `xdp-flow-monitor` é um protótipo acadêmico para estudar a detecção e a mitigação de ataques DDoS no Linux. Ele coleta estatísticas dos fluxos de rede, usa aprendizado de máquina para classificar janelas de tráfego e atualiza a lista de bloqueio consultada pelo XDP quando o classificador indica um ataque.

O projeto inclui uma reprodução adaptada dos experimentos de Chen et al. (2024), descritos em *Efficient DDoS Detection and Mitigation in Cloud Data Centers Using eBPF and XDP*. O [relato da reprodução](REPRODUCAO.md) detalha o protocolo do artigo e as adaptações para o laboratório.

## Primeiros passos

Instale e compile o monitor **no computador Linux que tem a interface de rede que você quer observar**. O procedimento abaixo usa Ubuntu 24.04 em x86-64 e requer acesso a `sudo` para anexar o programa XDP. Para a primeira execução, escolha uma interface de teste ou uma VM com acesso ao console.

### 1. Instalar as dependências do sistema

```bash
sudo apt update
sudo apt install git make gcc clang libbpf-dev libelf-dev zlib1g-dev \
  python3-venv iproute2 iputils-ping linux-tools-common "linux-tools-$(uname -r)"
```

### 2. Clonar o projeto e entrar na pasta

```bash
git clone https://github.com/adudacoelho/xdp-flow-monitor.git
cd xdp-flow-monitor
```

Se você já tem uma cópia do repositório, abra um terminal na raiz dela e siga para a próxima etapa.

### 3. Preparar o ambiente Python

```bash
python3 -m venv .venv
.venv/bin/python -m pip install numpy==1.26.4 xgboost==2.1.4
```

### 4. Compilar o monitor

```bash
bpftool version
make build-monitor
```

O Makefile compila o programa eBPF, gera o cabeçalho com o `bpftool` e produz o executável `build/flow_monitor`.

### 5. Iniciar o classificador

Na raiz do repositório, inicie o classificador em segundo plano:

```bash
ML_LOG=$(mktemp /tmp/xdp-flow-monitor-ml.XXXXXX)
.venv/bin/python -u src/ml/ml_daemon.py > "$ML_LOG" 2>&1 &
ML_PID=$!
cat "$ML_LOG"
```

O daemon carrega o modelo versionado em `modelos/ddos_model.ubj`. Se o log ainda estiver vazio, aguarde alguns segundos e rode `cat "$ML_LOG"` novamente. Prossiga quando aparecer `Escutando em /tmp/ml_engine.sock`.

### 6. Anexar o monitor à interface (attach)

No mesmo terminal, liste as interfaces ativas e seus IPv4s:

```bash
ip -br -4 addr show up
```

Escolha uma linha com `UP` e um IPv4, como `eno12399np0 UP 10.50.1.91/24`. O primeiro campo é o nome da interface. Substitua o nome do exemplo pela interface que recebe o tráfego que você quer observar:

```bash
IFACE=eno12399np0
sudo bpftool net show dev "$IFACE"
sudo ./build/flow_monitor "$IFACE"
```

O `bpftool` mostra se já existe um programa XDP na interface. Use uma interface livre para a primeira execução. O monitor imprime `Monitoramento iniciado na interface...` e fica em primeiro plano, mostrando as janelas à medida que recebe tráfego e elas fecham.

**Para conferir a coleta no mesmo computador**, abra um segundo terminal. Envie um ping ao gateway da interface monitorada. As respostas chegam pela interface e podem ser observadas pelo XDP. Use o mesmo nome de interface que você passou ao monitor:

```bash
IFACE=eno12399np0
ip -4 route show default dev "$IFACE"
```

Se aparecer uma rota como `default via 10.50.1.1 dev eno12399np0`, use o endereço que aparece depois de `via`:

```bash
ping -I "$IFACE" -c 100 10.50.1.1
```

Se a interface estiver sem rota padrão, use o IPv4 de um equipamento acessível por ela, como outro host da mesma rede que responda a ping. O comando sai do próprio computador monitorado. Use o endereço desse equipamento como destino, pois o Linux pode tratar um ping ao próprio IPv4 localmente, sem passar pela interface.

O ping padrão envia aproximadamente uma solicitação por segundo. Com `-c 100`, o teste dura cerca de 100 segundos e permite observar várias janelas de cinco segundos. Se o monitor receber cinco respostas em uma janela, a taxa observada será de aproximadamente 1 pacote/s. O tamanho médio pode cair se as respostas de ping forem menores que os outros pacotes observados naquela janela.

### 7. Encerrar e desanexar (detach)

No terminal do monitor, pressione **Ctrl+C**. O executável desanexa seu programa XDP e informa `Monitoramento encerrado.` Quando o prompt voltar, pare o classificador e confira o detach:

```bash
kill "$ML_PID"
sudo bpftool net show dev "$IFACE"
```

### Outros modos de uso

- **Reproduzir os experimentos no servidor** · Siga a [preparação do laboratório Docker/Containerlab](testes/testes-chen/PREPARANDOSERVIDOR.md).
- **Treinar e executar na VM** · Consulte o [guia de treinamento e execução](GUIA-TREINAMENTO-E-EXECUCAO.md).
- **Ver apenas a inferência com o CSV sintético** · Rode `make demo-csv-check` para conferir os arquivos e `make demo-csv` para mostrar uma previsão por vez.

## Arquitetura do software

![Fluxo de pacotes no kernel e de estatísticas no espaço de usuário, da coleta eBPF à classificação com XGBoost e à atualização da lista de bloqueio](<docs/imagens/Fluxograma técnico de processamento de pacotes_README da raiz.png>)

### Coleta no kernel

Na chegada do pacote, o programa eBPF lê os cabeçalhos e identifica o fluxo. Para TCP e UDP, a chave combina os endereços IP, as portas de origem e destino e o protocolo. Antes de atualizar os contadores, o programa verifica se o IP de origem está na lista de bloqueio. Se estiver, o XDP descarta o pacote. Para o tráfego monitorado que passa, o programa atualiza estatísticas como contagem de pacotes, bytes e flags TCP e tenta publicar uma cópia dos contadores no ring buffer. O pacote segue para a pilha de rede enquanto as estatísticas seguem para análise. [Código da coleta e do filtro](src/bpf/flow_monitor.bpf.c)

### Leitura dos eventos e cálculo das janelas

O monitor em C lê os eventos do ring buffer. O monitor calcula a diferença entre o valor atual e o anterior de cada fluxo. Por exemplo, se um evento informa 10 pacotes e o seguinte informa 12, o monitor soma apenas 2. As diferenças dos fluxos com o mesmo IP de origem são reunidas em uma janela de 5 segundos. Ao fechar a janela, o monitor calcula características como pacotes por segundo, bytes por segundo e tamanho médio dos pacotes. [Leitura no monitor](src/monitor/main.c) · [Cálculo das janelas](src/monitor/window.c)

### Classificação e aplicação do bloqueio

O monitor envia ao daemon Python, por um socket Unix, o IP de origem e as dez características da janela. O XGBoost gera uma pontuação. Se ela passa de 0,5, o daemon responde com uma decisão de ataque e o monitor tenta inserir o endereço no mapa de bloqueio consultado pelo XDP. Se a inserção for bem-sucedida, os próximos pacotes monitorados daquele IP são descartados enquanto a entrada estiver no mapa. [Código do classificador](src/ml/ml_daemon.py)

### Treinamento e avaliação offline

Os scripts em `src/ml/` leem os fluxos rotulados do CSV e preparam as mesmas dez características esperadas pelo classificador, incluindo a conversão da duração para segundos. O script de treinamento salva o XGBoost em `modelos/`. O avaliador do 4D treina oito classificadores e calcula métricas em uma partição de teste separada. [Treinamento](src/ml/train_model.py) · [Avaliação offline](src/ml/evaluate_models.py)

## Documentação

O [relato da reprodução](REPRODUCAO.md) explica o que o artigo de Chen et al. avaliou e como o protocolo foi adaptado ao nosso laboratório. Para executar o projeto, comece pelo caminho indicado em **Primeiros passos** para o seu ambiente. A configuração da rede e da imagem dos containers fica em `lab/`.

### Experimentos e resultados

Cada etapa tem um roteiro em [`testes/testes-chen/`](testes/testes-chen/). O 4A descreve o ambiente, o 4B avalia a coleta, o 4C compara os filtros, o 4D avalia a classificação offline e o 4E trata do sistema integrado. Use esses arquivos para entender a montagem e a ordem de execução dos testes.

Os números, gráficos e interpretações ficam em [`docs/testes-chen/`](docs/testes-chen/), nas pastas `tabelas-4b` a `tabelas-4e`. Abra o `comparacao.md` da etapa que você quer consultar. Os diagnósticos técnicos ficam em `testes/diagnostico/`, e o material visual da defesa fica em `docs/apresentacao/`.

## Considerações

- **Desempenho em laboratório.** Os resultados de 4B e 4C descrevem as configurações testadas. Incluem medições do servidor inteiro e séries com poucas repetições.
- **Classificação offline.** No 4D, os oito modelos acertaram os 2.000 fluxos da partição de teste do CSV sintético. Nesse conjunto, características como pacotes por segundo já separavam bem as classes. A avaliação com capturas reais segue em aberto.
- **Sistema integrado.** O 4E gerou medições preliminares de vazão, CPU e memória. A rodada disponível ficou sem decisões de ataque ou bloqueios registrados pelo detector. A validação da detecção e do bloqueio sob carga UDP segue pendente.
