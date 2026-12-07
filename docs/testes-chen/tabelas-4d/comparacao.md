# Avaliação IV-D — classificação offline

Gerado por `python3 scripts/resumir_4d.py`. Usados os resultados já baixados; nenhum treinamento foi executado nesta análise.

## Resultado e interpretação

Foram encontradas 2 avaliações completas dos oito modelos, 2 treinamentos isolados e 4 tentativas sem resultados completos. As tentativas sem métricas não entram na comparação.

A tabela principal usa a avaliação `20261116T230326583276488-ml-evaluate-fig7-sintetico-repo-r1`. Dataset registrado: `/workspace/xdp-flow-monitor-main/dataset/synthetic_ddos.csv`; duração em `us`; MAX_ROWS=20000, CV=0, JOBS=2. O CSV versionado agora está em [dados/synthetic_ddos.csv](../../../dados/synthetic_ddos.csv).

O log registra 8000 amostras de treino e 2000 de teste.
A implementação usa split estratificado 80/20 com seed 42. MAX_ROWS=20000 é apenas o teto; o CSV contém 10000 linhas. O avaliador treina cada modelo: não está apenas consultando o ddos_model.ubj existente.

### Métricas da avaliação mais recente

| Modelo | Acurácia % | Precisão % | Recall % | F1 % | TNR % | TPR % | TN | FP | FN | TP |
|---|---|---|---|---|---|---|---|---|---|---|
| Logistic Regression | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 | 1000 | 0 | 0 | 1000 |
| Naive Bayes | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 | 1000 | 0 | 0 | 1000 |
| KNN | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 | 1000 | 0 | 0 | 1000 |
| SVM (RBF) | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 | 1000 | 0 | 0 | 1000 |
| Decision Tree | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 | 1000 | 0 | 0 | 1000 |
| Random Forest | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 | 1000 | 0 | 0 | 1000 |
| MLP (DL) | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 | 1000 | 0 | 0 | 1000 |
| XGBoost | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 | 1000 | 0 | 0 | 1000 |

Todos os modelos tiveram TN=1000, TP=1000, FP=0 e FN=0 nas avaliações compatíveis. Isso confirma o funcionamento do executor nesse conjunto; não diferencia a capacidade dos modelos e não demonstra detecção perfeita de tráfego real.

### Tempos observados

Tempos de ajuste em segundos e inferência em microssegundos por amostra, calculada dividindo o tempo de uma predição em lote pelo número de amostras. Não é latência individual medida nem tempo por pacote da rede. Não comparar diretamente com a Tabela II de Chen.

| Modelo | Treino 1 (s) | Inferência lote 1 (µs/amostra) | Treino 2 (s) | Inferência lote 2 (µs/amostra) |
|---|---|---|---|---|
| Logistic Regression | 0.0559 | 2.019 | 0.0593 | 1.903 |
| Naive Bayes | 0.0048 | 0.558 | 0.0048 | 0.561 |
| KNN | 0.0115 | 40.821 | 0.0113 | 34.078 |
| SVM (RBF) | 0.0115 | 1.301 | 0.0114 | 1.270 |
| Decision Tree | 0.0059 | 0.290 | 0.0058 | 0.286 |
| Random Forest | 0.1388 | 11.349 | 0.1381 | 6.274 |
| MLP (DL) | 0.2678 | 1.625 | 0.2665 | 1.058 |
| XGBoost | 0.0821 | 1.495 | 0.0799 | 3.620 |

- Medição 1: `20261116T225659362785841-ml-evaluate-fig7-sintetico-repo-r1`.
- Medição 2: `20261116T230326583276488-ml-evaluate-fig7-sintetico-repo-r1`.

As execuções reutilizam o mesmo dataset, parâmetros e código registrados; a partição tem seed fixa. Não são duas validações independentes de generalização. Tempos são medições pontuais, sem aquecimento e protocolo de benchmark registrado; variações não justificam um ranking definitivo de eficiência.

## Conferência do dataset

SHA256 registrado: `d23efb629bc9b734bb7e3ccce694354e3b6b097954731fb76706b56a6fe734da`.

O hash do CSV local coincide com o usado no servidor. A inspeção local encontrou:

- 10000 linhas; 5000 BENIGN, 5000 DDoS.
- 0 linhas exatamente duplicadas no CSV completo; isso não exclui outras formas de dependência entre amostras.
- 2417 linhas com tamanho mínimo maior que o médio, uma inconsistência física das features.

### Faixas que separam as classes

| Feature | BENIGN | DDoS |
|---|---|---|
| Flow Packets/s | 1.053 a 999.461 | 190001.488 a 499634415.730 |
| Flow Bytes/s | 115.759 a 99967.353 | 5418322.767 a 24999303823.463 |
| SYN Flag Count | 0.000 a 2.000 | 549738.000 a 1999586242.000 |
| Packet Length Mean | 100.143 a 1399.478 | 40.000 a 59.999 |

As faixas dessas features não se sobrepõem entre BENIGN e DDoS. Uma regra simples em uma delas já separa as classes no CSV completo; por exemplo, Flow Packets/s > 10000. Isso explica por que acertos perfeitos são compatíveis com a construção fácil do conjunto, sem exigir capacidade de generalização para dados reais. Não houve alteração ou correção silenciosa do CSV.

## Treinamento isolado XGBoost

| Pasta | Hash do modelo |
|---|---|
| 20261116T225710535117130-ml-xgb-sintetico-repo-r1 | 445e3e31a85d69cc4c1a012ba67a39b1acb5fd909f0c3227f57991839232fe10 |
| 20261116T230340979576644-ml-xgb-sintetico-repo-r1 | 445e3e31a85d69cc4c1a012ba67a39b1acb5fd909f0c3227f57991839232fe10 |

Os logs de treino ficam nas pastas originais. O treinamento isolado não adiciona um novo classificador à tabela de oito modelos e não substitui automaticamente o modelo carregado pelo daemon.

## Tentativas e rastreabilidade

| Pasta | Tipo | Estado | Observação |
|---|---|---|---|
| 20261116T213121727723184-ml-evaluate-fig7-real-r1 | avaliação | sem resultado completo | Não incluir na comparação; nenhum resultado de modelo disponível. |
| 20261116T213134499793230-ml-evaluate-fig7-real-r1 | avaliação | sem resultado completo | Não incluir na comparação; nenhum resultado de modelo disponível. |
| 20261116T213244910921730-ml-evaluate-fig7-real-r1 | avaliação | sem resultado completo | Não incluir na comparação; nenhum resultado de modelo disponível. |
| 20261116T225659362785841-ml-evaluate-fig7-sintetico-repo-r1 | avaliação | artefatos completos |  |
| 20261116T225710535117130-ml-xgb-sintetico-repo-r1 | treino | modelo e log presentes |  |
| 20261116T225718457912404-ml-evaluate-fig7-real-r1 | avaliação | sem resultado completo | Não incluir na comparação; nenhum resultado de modelo disponível. |
| 20261116T230326583276488-ml-evaluate-fig7-sintetico-repo-r1 | avaliação | artefatos completos |  |
| 20261116T230340979576644-ml-xgb-sintetico-repo-r1 | treino | modelo e log presentes |  |

Arquivos ausentes podem indicar interrupção ou cópia incompleta. Pelas saídas anteriores da sessão, as tentativas fig7-real-r1 falharam porque Syn.csv não existia; os diretórios sozinhos não comprovam a causa de todas as falhas.

## Gráficos da avaliação mais recente

![Métricas dos oito modelos](../../imagens/4d-metricas-classificacao.png)

![Taxas de detecção por classe](../../imagens/4d-taxas-deteccao.png)

## Conclusão e próximos passos

O 4D funcionou como validação do pipeline offline com o CSV sintético do repositório. O empate em 100% não demonstra superioridade do XGBoost nem reproduz a classificação com os dados reais/estendidos do artigo. Não avalia captura, bloqueio de IPs ou desempenho do sistema integrado.

Para avançar, corrigir e identificar a construção dos dados sintéticos, testar classes com sobreposição e depois avaliar dados reais com partições independentes por captura/dia/origem. Não usar a acurácia atual como evidência de eficácia em produção. Para os tempos, usar repetições e um protocolo específico de inferência.

CSV detalhado: [rodadas.csv](rodadas.csv). Inventário de tentativas: [tentativas.csv](tentativas.csv). Metadados, hashes, modelos e logs originais permanecem em results-servidor/target.
