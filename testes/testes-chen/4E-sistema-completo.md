# IV-E — Sistema completo

**Roteiro preliminar: ainda há pendências de instrumentação e de validação do
detector.** Os comandos abaixo não produzem, sozinhos, uma reprodução válida
dos tempos por etapa ou da detecção do artigo.

**Comece pelo experimento 2, abaixo: ele não precisa de PCAP.** O experimento 1
permanece pendente e está explicado no final; não execute `editcap`, `tcprewrite`
ou replay nesta validação.

## Antes de começar — já dentro do servidor

Conclua [PREPARANDOSERVIDOR.md](PREPARANDOSERVIDOR.md), incluindo
`make clab-check` e `make clab-build`. Se o código mudou, atualize o repositório
e reconstrua o laboratório antes dos testes, conforme esse roteiro.

**Já dentro do servidor**, use um terminal separado para cada função abaixo.
Ajuste `~/xdp-flow-monitor` se o projeto estiver em outro caminho.

| Terminal | Container | Função |
| --- | --- | --- |
| 1 | `target` | Serviço que recebe conexões |
| 2 | `target` | Observação e coleta de métricas |
| 3 | `generator` | Geração de tráfego |
| 4 | `generator` | Tráfego TCP simultâneo ao ataque |

### TERMINAL 1 — Serviço que recebe conexões

**Já dentro do servidor**, entre no repositório e abra o container `target`:

```bash
cd ~/xdp-flow-monitor/testes/testes-chen
make clab-shell NODE=target
```

### TERMINAL 2 — Observação e coleta de métricas

**Já dentro do servidor**, entre no repositório e abra o container `target`:

```bash
cd ~/xdp-flow-monitor/testes/testes-chen
make clab-shell NODE=target
```

### TERMINAL 3 — Geração de tráfego

**Já dentro do servidor**, entre no repositório e abra o container `generator`:

```bash
cd ~/xdp-flow-monitor/testes/testes-chen
make clab-shell NODE=generator
```

### TERMINAL 4 — Tráfego TCP simultâneo ao ataque

**Já dentro do servidor**, entre no repositório e abra o container `generator`:

```bash
cd ~/xdp-flow-monitor/testes/testes-chen
make clab-shell NODE=generator
```

O shell abre em `/workspace/testes/testes-chen/containers` com o prompt em
verde automaticamente pelo comando `make clab-shell`. Confira o prompt:
`root@target` nos terminais de serviço/observação/classificação e
`root@generator` nos terminais de carga. Se já estiver no container correto:

```bash
cd /workspace/testes/testes-chen/containers
```

Execute os comandos de cada teste somente no terminal indicado. Os serviços e
as coletas ocupam seus terminais até terminar; não cole todos os blocos em um
único shell. Para sair do container e voltar ao servidor, use `exit 0`.
Os comandos abaixo usam `make -s` para ocultar a listagem interna do Makefile;
as mensagens do teste e os erros continuam aparecendo.

## Experimento 2 — Sistema completo versus Snort (Figura 8)

### TERMINAL 1 — TARGET: iniciar o serviço

```bash
make -s serve SERVICE=iperf DURATION=1200 RUN=fig8-server
```

Mantenha esse terminal ocupado. Se o iperf já estiver ativo na porta 80, use o
serviço existente; não inicie outro. Se a porta estiver ocupada pelo Ethr do 4B,
encerre aquele serviço antes de iniciar o iperf. O serviço termina após 1200 s;
reinicie-o com o comando acima antes da próxima rodada se ele já tiver encerrado.

## Validação inicial — 5.000 pps, primeira repetição

Execute os três cenários abaixo, um por vez. Deixe os comandos dos terminais 3
e 4 preparados antes de iniciar a observação. Quando o terminal 2 mostrar
**PRONTO**, inicie imediatamente o UDP no terminal 3 e, logo em seguida, o TCP
no terminal 4. Procure iniciar o TCP em menos de 10 s após o UDP, para caber
inteiramente dentro dos 120 s de ataque. Não espere o UDP terminar para iniciar TCP.

Antes do próximo cenário, espere **os terminais 2, 3 e 4** voltarem ao prompt.
Se a observação falhar antes de PRONTO, não inicie as cargas. Se a VPN atrasar
os comandos e não houver a sobreposição prevista, preserve a tentativa e
registre-a como incompleta. O terminal 1 continua ocupado pelo serviço.

### baseline — 5,000 pps solicitados

**TERMINAL 2 — TARGET: iniciar observação**

```bash
make -s observe MODE=baseline DURATION=150 RUN=fig8-baseline-5000-r1
```

**TERMINAL 3 — GENERATOR: após PRONTO, iniciar UDP**

```bash
make -s traffic KIND=udp PPS=5000 DURATION=120 RUN=fig8-baseline-5000-r1
```

**TERMINAL 4 — GENERATOR: logo após iniciar UDP, iniciar TCP**

```bash
make -s traffic KIND=tcp DURATION=110 RUN=fig8-baseline-5000-tcp-r1
```

### snort — 5,000 pps solicitados

**TERMINAL 2 — TARGET: iniciar observação**

```bash
make -s observe MODE=snort DURATION=150 RUN=fig8-snort-5000-r1
```

**TERMINAL 3 — GENERATOR: após PRONTO, iniciar UDP**

```bash
make -s traffic KIND=udp PPS=5000 DURATION=120 RUN=fig8-snort-5000-r1
```

**TERMINAL 4 — GENERATOR: logo após iniciar UDP, iniciar TCP**

```bash
make -s traffic KIND=tcp DURATION=110 RUN=fig8-snort-5000-tcp-r1
```

### detector — 5,000 pps solicitados

**TERMINAL 2 — TARGET: iniciar observação**

```bash
make -s observe MODE=detector-current DURATION=150 RUN=fig8-detector-5000-r1
```

**TERMINAL 3 — GENERATOR: após PRONTO, iniciar UDP**

```bash
make -s traffic KIND=udp PPS=5000 DURATION=120 RUN=fig8-detector-5000-r1
```

**TERMINAL 4 — GENERATOR: logo após iniciar UDP, iniciar TCP**

```bash
make -s traffic KIND=tcp DURATION=110 RUN=fig8-detector-5000-tcp-r1
```

## Outras taxas — somente após validar os três cenários iniciais

Os blocos abaixo já têm os parâmetros preenchidos para a primeira repetição.
Abra apenas a taxa que pretende executar. Faça um cenário por vez, com o mesmo
procedimento de PRONTO e sobreposição UDP/TCP. As taxas são solicitadas ao
gerador; verifique a taxa realmente alcançada e aumente gradualmente.

<details>
<summary>10,000 pps — baseline, Snort e detector (r1)</summary>

### baseline — 10,000 pps solicitados

**TERMINAL 2 — TARGET: iniciar observação**

```bash
make -s observe MODE=baseline DURATION=150 RUN=fig8-baseline-10000-r1
```

**TERMINAL 3 — GENERATOR: após PRONTO, iniciar UDP**

```bash
make -s traffic KIND=udp PPS=10000 DURATION=120 RUN=fig8-baseline-10000-r1
```

**TERMINAL 4 — GENERATOR: logo após iniciar UDP, iniciar TCP**

```bash
make -s traffic KIND=tcp DURATION=110 RUN=fig8-baseline-10000-tcp-r1
```

### snort — 10,000 pps solicitados

**TERMINAL 2 — TARGET: iniciar observação**

```bash
make -s observe MODE=snort DURATION=150 RUN=fig8-snort-10000-r1
```

**TERMINAL 3 — GENERATOR: após PRONTO, iniciar UDP**

```bash
make -s traffic KIND=udp PPS=10000 DURATION=120 RUN=fig8-snort-10000-r1
```

**TERMINAL 4 — GENERATOR: logo após iniciar UDP, iniciar TCP**

```bash
make -s traffic KIND=tcp DURATION=110 RUN=fig8-snort-10000-tcp-r1
```

### detector — 10,000 pps solicitados

**TERMINAL 2 — TARGET: iniciar observação**

```bash
make -s observe MODE=detector-current DURATION=150 RUN=fig8-detector-10000-r1
```

**TERMINAL 3 — GENERATOR: após PRONTO, iniciar UDP**

```bash
make -s traffic KIND=udp PPS=10000 DURATION=120 RUN=fig8-detector-10000-r1
```

**TERMINAL 4 — GENERATOR: logo após iniciar UDP, iniciar TCP**

```bash
make -s traffic KIND=tcp DURATION=110 RUN=fig8-detector-10000-tcp-r1
```

</details>

<details>
<summary>50,000 pps — baseline, Snort e detector (r1)</summary>

### baseline — 50,000 pps solicitados

**TERMINAL 2 — TARGET: iniciar observação**

```bash
make -s observe MODE=baseline DURATION=150 RUN=fig8-baseline-50000-r1
```

**TERMINAL 3 — GENERATOR: após PRONTO, iniciar UDP**

```bash
make -s traffic KIND=udp PPS=50000 DURATION=120 RUN=fig8-baseline-50000-r1
```

**TERMINAL 4 — GENERATOR: logo após iniciar UDP, iniciar TCP**

```bash
make -s traffic KIND=tcp DURATION=110 RUN=fig8-baseline-50000-tcp-r1
```

### snort — 50,000 pps solicitados

**TERMINAL 2 — TARGET: iniciar observação**

```bash
make -s observe MODE=snort DURATION=150 RUN=fig8-snort-50000-r1
```

**TERMINAL 3 — GENERATOR: após PRONTO, iniciar UDP**

```bash
make -s traffic KIND=udp PPS=50000 DURATION=120 RUN=fig8-snort-50000-r1
```

**TERMINAL 4 — GENERATOR: logo após iniciar UDP, iniciar TCP**

```bash
make -s traffic KIND=tcp DURATION=110 RUN=fig8-snort-50000-tcp-r1
```

### detector — 50,000 pps solicitados

**TERMINAL 2 — TARGET: iniciar observação**

```bash
make -s observe MODE=detector-current DURATION=150 RUN=fig8-detector-50000-r1
```

**TERMINAL 3 — GENERATOR: após PRONTO, iniciar UDP**

```bash
make -s traffic KIND=udp PPS=50000 DURATION=120 RUN=fig8-detector-50000-r1
```

**TERMINAL 4 — GENERATOR: logo após iniciar UDP, iniciar TCP**

```bash
make -s traffic KIND=tcp DURATION=110 RUN=fig8-detector-50000-tcp-r1
```

</details>

<details>
<summary>100,000 pps — baseline, Snort e detector (r1)</summary>

### baseline — 100,000 pps solicitados

**TERMINAL 2 — TARGET: iniciar observação**

```bash
make -s observe MODE=baseline DURATION=150 RUN=fig8-baseline-100000-r1
```

**TERMINAL 3 — GENERATOR: após PRONTO, iniciar UDP**

```bash
make -s traffic KIND=udp PPS=100000 DURATION=120 RUN=fig8-baseline-100000-r1
```

**TERMINAL 4 — GENERATOR: logo após iniciar UDP, iniciar TCP**

```bash
make -s traffic KIND=tcp DURATION=110 RUN=fig8-baseline-100000-tcp-r1
```

### snort — 100,000 pps solicitados

**TERMINAL 2 — TARGET: iniciar observação**

```bash
make -s observe MODE=snort DURATION=150 RUN=fig8-snort-100000-r1
```

**TERMINAL 3 — GENERATOR: após PRONTO, iniciar UDP**

```bash
make -s traffic KIND=udp PPS=100000 DURATION=120 RUN=fig8-snort-100000-r1
```

**TERMINAL 4 — GENERATOR: logo após iniciar UDP, iniciar TCP**

```bash
make -s traffic KIND=tcp DURATION=110 RUN=fig8-snort-100000-tcp-r1
```

### detector — 100,000 pps solicitados

**TERMINAL 2 — TARGET: iniciar observação**

```bash
make -s observe MODE=detector-current DURATION=150 RUN=fig8-detector-100000-r1
```

**TERMINAL 3 — GENERATOR: após PRONTO, iniciar UDP**

```bash
make -s traffic KIND=udp PPS=100000 DURATION=120 RUN=fig8-detector-100000-r1
```

**TERMINAL 4 — GENERATOR: logo após iniciar UDP, iniciar TCP**

```bash
make -s traffic KIND=tcp DURATION=110 RUN=fig8-detector-100000-tcp-r1
```

</details>

<details>
<summary>150,000 pps — baseline, Snort e detector (r1)</summary>

### baseline — 150,000 pps solicitados

**TERMINAL 2 — TARGET: iniciar observação**

```bash
make -s observe MODE=baseline DURATION=150 RUN=fig8-baseline-150000-r1
```

**TERMINAL 3 — GENERATOR: após PRONTO, iniciar UDP**

```bash
make -s traffic KIND=udp PPS=150000 DURATION=120 RUN=fig8-baseline-150000-r1
```

**TERMINAL 4 — GENERATOR: logo após iniciar UDP, iniciar TCP**

```bash
make -s traffic KIND=tcp DURATION=110 RUN=fig8-baseline-150000-tcp-r1
```

### snort — 150,000 pps solicitados

**TERMINAL 2 — TARGET: iniciar observação**

```bash
make -s observe MODE=snort DURATION=150 RUN=fig8-snort-150000-r1
```

**TERMINAL 3 — GENERATOR: após PRONTO, iniciar UDP**

```bash
make -s traffic KIND=udp PPS=150000 DURATION=120 RUN=fig8-snort-150000-r1
```

**TERMINAL 4 — GENERATOR: logo após iniciar UDP, iniciar TCP**

```bash
make -s traffic KIND=tcp DURATION=110 RUN=fig8-snort-150000-tcp-r1
```

### detector — 150,000 pps solicitados

**TERMINAL 2 — TARGET: iniciar observação**

```bash
make -s observe MODE=detector-current DURATION=150 RUN=fig8-detector-150000-r1
```

**TERMINAL 3 — GENERATOR: após PRONTO, iniciar UDP**

```bash
make -s traffic KIND=udp PPS=150000 DURATION=120 RUN=fig8-detector-150000-r1
```

**TERMINAL 4 — GENERATOR: logo após iniciar UDP, iniciar TCP**

```bash
make -s traffic KIND=tcp DURATION=110 RUN=fig8-detector-150000-tcp-r1
```

</details>

Esta passagem inicial é de validação. Após confirmar serviço, sobreposição,
alertas, bloqueio e continuidade do TCP legítimo, a campanha final exige pelo
menos cinco repetições por condição e ordem alternada dos comparadores. Os
comandos acima não executam automaticamente essas repetições. Não trate uma
única passagem como comparação estatística definitiva.

## Onde os dados ficam

No servidor, os resultados aparecem em `testes/testes-chen/results-servidor/`:

- `target/`: observação, CPU, memória, rede e logs do Snort ou detector.
- `generator/`: UDP e TCP, em pastas separadas.

Os RUNs da observação e do UDP são iguais. O TCP acrescenta `-tcp` antes de
`-r1`, para identificar o tráfego legítimo simultâneo daquela mesma condição.
Confira os horários de início/fim para associar os três arquivos e determinar
a sobreposição real. Baixe tudo por [OBTENDORESULTADOS.md](OBTENDORESULTADOS.md).

## Interpretação e pendências

Para permitir tráfego TCP legítimo simultâneo ao UDP, cada tipo de carga usa um
lock próprio. As janelas de medição são diferentes: CPU/memória durante os 120 s
de ataque e throughput durante os 110 s sobrepostos. Isso é uma adaptação explícita;
sincronização automática de 120 s para todas as métricas ainda não foi implementada.

O Makefile gera `snort.conf` na pasta da execução usando a regra de UDP da Tabela III com limiar de 100 eventos em 10 s
por origem, SID 1000003. `EXTERNAL_NET` foi definido como a vítima para a regra
disparar neste laboratório. A ação é **alert**, não bloqueio. `snort -T` valida
a configuração antes de observar. O pacote instalado é Snort 2, não Snort 3.

`detector-current` inicia o daemon e o monitor sem mudar seu código ou modelo.
A contagem por deltas e o fechamento periódico foram integrados; ainda precisam
de validação no servidor. A procedência e a escala do modelo versionado continuam
pendentes e impedem tratar a rodada como reprodução validada da detecção. Após as correções, valide bloqueio, falsos positivos,
continuidade do tráfego legítimo e latência até bloquear, antes da série completa.


## Experimento 1 — Replay e tempos por etapa (Tabela II): pendente

**Não executar nesta passagem.** O projeto não fornece uma captura de entrada
para replay. PCAP/PCAPNG contém pacotes de rede capturados; o CSV do 4D contém
features e não o substitui. Os nomes de arquivos de captura que apareciam no
roteiro anterior eram exemplos, não arquivos existentes.

Para retomar essa parte, precisamos obter ou produzir uma captura identificada,
selecionar o sentido atacante → vítima, preservar o original e adaptar endereços
e MACs ao laboratório. Só então devem ser definidos os comandos de conversão e
replay a partir do arquivo efetivamente disponível.

Além do PCAP, faltam instrumentação e definição dos tempos individuais de coleta,
inferência e filtragem, com medição de overhead e amostras persistidas. Replay
sozinho não mede esses tempos. Inferência por janela não é tempo por pacote;
não dividir a duração pelo total de pacotes para obter essa latência.

Registre esta parte como **não executada**. O experimento 2 é independente e não
substitui a Tabela II. Portanto, executar a comparação com Snort não conclui todo
o 4E nem comprova os tempos por etapa publicados no artigo.
