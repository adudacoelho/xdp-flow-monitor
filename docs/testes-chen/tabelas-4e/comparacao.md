# Avaliação IV-E — sistema completo

Gerado por `python3 scripts/resumir_4e.py`, usando os resultados locais já baixados. Dados brutos preservados.

## Escopo: o que foi e não foi executado

- **Experimento 1 / Tabela II: não executado.** Não havia PCAP de entrada disponível. Também faltava instrumentação dos tempos de coleta, inferência e filtragem; fornecer uma captura, sozinho, não resolveria essa parte.
- **Experimento 2 / Figura 8: validação preliminar disponível.** Foram encontrados baseline, Snort e detector com carga UDP solicitada de 5000 pps e TCP simultâneo. O CSV detalhado mantém todas as tentativas disponíveis, sem juntar datas ou escolher rodadas silenciosamente.
- As execuções atravessam a meia-noite UTC de 16 para 17/11/2026. Isso não significa automaticamente mudança de configuração. Não há repetições equilibradas nem série de intensidades suficientes para reproduzir a curva do artigo.

## Recursos e throughput

**CPU e memória são do servidor inteiro**, incluindo gerador e outros processos, não do target/detector isoladamente. CPU e memória abaixo usam apenas amostras completas de 1 s durante o UDP. CPU = 100 − %idle das linhas all; memória = kbmemused / 1024.

Throughput é o recebido no JSON iperf, referente à transferência TCP inteira. Não foi recalculado para o intervalo sobreposto ao UDP. Portanto, a linha com TCP fora do UDP não é uma referência equivalente para calcular percentuais de queda.

| Cenário | Estado da coleta | UDP enviado pps | TCP Gbit/s | Retransmissões TCP | CPU host % | Memória host MiB | Amostras CPU |
|---|---|---|---|---|---|---|---|
| baseline | revisar | 4707.28 | 6.71 | 0 | 4.66 | 1016.45 | 119 |
| snort | coleta completa | 4697.67 | 4.04 | 0 | 5.24 | 1050.43 | 119 |
| detector-current | coleta completa | 4702.17 | 5.97 | 127122 | 7.33 | 2712.83 | 119 |

## Sincronização das cargas

Durações externas calculadas dos arquivos epoch. Incluem inicialização/encerramento das ferramentas; não são tempos individuais de processamento.

| Cenário | UDP s | TCP s | Sobreposição s | TCP fora do UDP s | Observações |
|---|---|---|---|---|---|
| baseline | 120.04 | 110.17 | 106.80 | 3.37 | parte do TCP fora do ataque UDP |
| snort | 120.02 | 110.17 | 110.17 | 0 | Snort configurado como alert, não bloqueio |
| detector-current | 120.02 | 110.17 | 110.17 | 0 | nenhuma decisão de ataque no log; nenhum bloqueio registrado |

## Detecção e bloqueio

| Cenário | Alertas Snort SID 1000003 | Janelas do monitor | Decisões normal | Decisões ataque | Inserções blacklist no log | XDP anexado |
|---|---|---|---|---|---|---|
| baseline | — | — | — | — | — | — |
| snort | 5638 | — | — | — | — | — |
| detector-current | — | 9 | 9 | 0 | 0 | True |

O Snort está em modo de alerta: alertas não representam pacotes bloqueados nem taxa de detecção por pacote. O detector apresentou janelas classificadas como normal e não registrou decisão de ataque ou inserção na blacklist nessa passagem. Portanto, **esta execução não demonstrou detecção/bloqueio do UDP flood pelo nosso sistema**.

A ausência de decisões de ataque não permite calcular recall válido: não há alinhamento rotulado de cada janela, contadores de cobertura ou ground truth exportado pelo coletor. Não transformar contagens de logs em taxa de acurácia.

A quantidade pequena de janelas e taxas de janela inferiores ao envio justificam investigar cobertura: saturação do flow_map por portas variáveis, falhas de exportação e contrato do modelo são hipóteses. Os arquivos atuais não medem as falhas dos mapas/ring buffer para atribuir uma causa.

## Leitura dos resultados

- Nesta passagem o throughput do detector foi maior que o do Snort, mas isso **não comprova maior eficiência de proteção**: o Snort alertou, enquanto o detector não registrou ataques/bloqueios. São comportamentos funcionais diferentes.
- O detector também teve retransmissões TCP. Isso exige investigação de perdas/congestionamento e do próprio pipeline, sem atribuir a causa apenas ao classificador ou à VPN. A VPN transporta o controle SSH; a carga entre containers fica no servidor.
- A diferença de CPU/memória do host não isola o custo de Snort, ML ou XDP. Faltam métricas por processo/container e instrumentação do programa BPF.
- A referência baseline teve uma parte do TCP após o fim do UDP. Sua média mistura condições; não foi usada para calcular percentuais de ganho/perda.
- As taxas observadas de envio não são exatamente os 5000 pps solicitados. Estatísticas hping de ausência de resposta com origem simulada não demonstram descarte pela vítima.

## Rastreabilidade

| Observação target | Gerador UDP | Gerador TCP |
|---|---|---|
| 20261116T235351663314881-observe-fig8-baseline-5000-r1 | 20261116T235402865764984-traffic-fig8-baseline-5000-r1 | 20261116T235416105411148-traffic-fig8-baseline-5000-tcp-r1 |
| 20261116T235824640508526-observe-fig8-snort-5000-r1 | 20261116T235829509480008-traffic-fig8-snort-5000-r1 | 20261116T235835427788346-traffic-fig8-snort-5000-tcp-r1 |
| 20261117T000110748861248-observe-fig8-detector-5000-r1 | 20261117T000116307657462-traffic-fig8-detector-5000-r1 | 20261117T000121832431008-traffic-fig8-detector-5000-tcp-r1 |

3 observações catalogadas; 0 cargas sem associação única. Se a cópia estiver incompleta, conferir os logs no servidor antes de descartar uma tentativa.

## Próximos passos

1. Repetir a validação baseline com TCP totalmente dentro do intervalo UDP.
2. Validar se todas as origens/fluxos são coletados, exportar contadores de inserção e perdas, verificar contrato de features e procedência do modelo carregado.
3. Demonstrar bloqueio do UDP e preservação do TCP legítimo; acrescentar contadores de descarte e horários de decisões.
4. Separar CPU/memória do host, processos e container; medir custo XDP com instrumentação própria.
5. Só depois executar repetições equilibradas e as outras intensidades. O experimento 1 deve permanecer pendente até obter PCAP e instrumentar os tempos por etapa.

Detalhes numéricos: [rodadas.csv](rodadas.csv). Não houve alteração de modelos, datasets ou resultados originais nesta análise.
