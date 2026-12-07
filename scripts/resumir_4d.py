#!/usr/bin/env python3
"""Resume os artefatos IV-D baixados, sem treinar modelos ou alterar dados brutos."""
import argparse
import csv
import hashlib
import json
import os
import re
import shutil
from pathlib import Path

METRICS=['accuracy','precision','recall','f1','normal_detect_rate','atk_detect_rate']
EXPECTED={'Logistic Regression','Naive Bayes','KNN','SVM (RBF)','Decision Tree','Random Forest','MLP (DL)','XGBoost'}


def read(p):return p.read_text(errors='replace') if p.is_file() else ''


def params(p):return dict(x.split('=',1) for x in read(p).splitlines() if '=' in x)


def validate(rows):
    if len(rows)!=8 or {r['model'] for r in rows}!=EXPECTED:raise ValueError('esperados oito modelos distintos')
    for r in rows:
        tn,fp,fn,tp=[int(r[k]) for k in ['TN','FP','FN','TP']]
        if min(tn,fp,fn,tp)<0 or not tn+fp+fn+tp:raise ValueError('matriz inválida')
        ratios=[(tp+tn)/(tn+fp+fn+tp),tp/(tp+fp) if tp+fp else 0,
                tp/(tp+fn) if tp+fn else 0,2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0,
                tn/(tn+fp) if tn+fp else 0,tp/(tp+fn) if tp+fn else 0]
        if any(abs(float(r[k])-v)>1e-8 for k,v in zip(METRICS,ratios)):
            raise ValueError('métricas não correspondem à matriz')
        if float(r['fit_s'])<0 or float(r['predict_us_per_sample'])<0:raise ValueError('tempo negativo')


def table(head,rows):
    return ['| '+' | '.join(head)+' |','|'+'---|'*len(head)]+['| '+' | '.join(str(v).replace('|','/') for v in row)+' |' for row in rows]


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    default_out = Path('docs/testes-chen/tabelas-4d')
    ap.add_argument('--results',type=Path,default=Path('testes/testes-chen/results-servidor'))
    ap.add_argument('--out',type=Path,default=default_out)
    ap.add_argument('--dataset',type=Path,default=Path('dados/synthetic_ddos.csv'))
    args=ap.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    evaluations=[];attempts=[];models=[];trainings=[]
    for p in sorted((args.results/'target').glob('*-ml-*')):
        is_eval='-ml-evaluate-' in p.name
        entry=dict(directory=p.name,type='avaliação' if is_eval else 'treino',status='sem resultado completo',notes='')
        if is_eval and (p/'model_comparison.csv').exists():
            try:
                rows=list(csv.DictReader((p/'model_comparison.csv').open()))
                validate(rows)
                required=['evaluation.log','model_comparison.md','fig7a_metrics.png','fig7b_detect_rates.png','ml-parameters.txt','dataset.sha256','code.sha256']
                absent=[n for n in required if not (p/n).is_file()]
                if absent:raise ValueError('artefatos ausentes: '+', '.join(absent))
                evaluations.append((p,rows));entry['status']='artefatos completos'
                for r in rows:models.append(dict(directory=p.name,**r))
            except (ValueError,KeyError) as exc:entry['notes']=str(exc)
        elif not is_eval and (p/'ddos_model.ubj').exists() and (p/'training.log').exists():
            entry['status']='modelo e log presentes';trainings.append(p)
        else:entry['notes']='Não incluir na comparação; nenhum resultado de modelo disponível.'
        attempts.append(entry)
    if not evaluations:ap.error('Nenhuma avaliação completa encontrada')
    for filename,rows in [('rodadas.csv',models),('tentativas.csv',attempts)]:
        with (args.out/filename).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    latest,latest_rows=evaluations[-1];par=params(latest/'ml-parameters.txt')
    log=read(latest/'evaluation.log');split=re.search(r'Treino: (\d+) \| Teste: (\d+)',log)
    source_hash=read(latest/'dataset.sha256').split()[0]
    same=[(p,rs) for p,rs in evaluations if read(p/'dataset.sha256')==read(latest/'dataset.sha256') and read(p/'code.sha256')==read(latest/'code.sha256') and params(p/'ml-parameters.txt')==par]
    lines=['# Avaliação IV-D — classificação offline','',
           'Gerado por `python3 scripts/resumir_4d.py`. Usados os resultados já baixados; nenhum treinamento foi executado nesta análise.', '',
           '## Resultado e interpretação','',
           f'Foram encontradas {len(evaluations)} avaliações completas dos oito modelos, {len(trainings)} treinamentos isolados e {sum(x["status"]=="sem resultado completo" for x in attempts)} tentativas sem resultados completos. As tentativas sem métricas não entram na comparação.', '',
           f'A tabela principal usa a avaliação `{latest.name}`. Dataset registrado: `{par.get("DATA")}`; duração em `{par.get("DURATION_UNIT")}`; MAX_ROWS={par.get("MAX_ROWS")}, CV={par.get("CV")}, JOBS={par.get("JOBS")}.', '',
           f'O log registra {split[1]} amostras de treino e {split[2]} de teste.' if split else 'Partição não encontrada no log.',
           'A implementação usa split estratificado 80/20 com seed 42. MAX_ROWS=20000 é apenas o teto; o CSV contém 10000 linhas. O avaliador treina cada modelo: não está apenas consultando o ddos_model.ubj existente.', '',
           '### Métricas da avaliação mais recente','']
    lines+=table(['Modelo','Acurácia %','Precisão %','Recall %','F1 %','TNR %','TPR %','TN','FP','FN','TP'],[[r['model']]+[f'{float(r[k])*100:.2f}' for k in METRICS]+[r[k] for k in ['TN','FP','FN','TP']] for r in latest_rows])
    perfect=all(float(r[k])==1 for _,rs in same for r in rs for k in METRICS)
    if perfect:
        lines+=['','Todos os modelos tiveram TN=1000, TP=1000, FP=0 e FN=0 nas avaliações compatíveis. Isso confirma o funcionamento do executor nesse conjunto; não diferencia a capacidade dos modelos e não demonstra detecção perfeita de tráfego real.']
    lines+=['','### Tempos observados','',
            'Tempos de ajuste em segundos e inferência em microssegundos por amostra, calculada dividindo o tempo de uma predição em lote pelo número de amostras. Não é latência individual medida nem tempo por pacote da rede. Não comparar diretamente com a Tabela II de Chen.', '']
    columns=['Modelo']
    for i,_ in enumerate(same,1):columns += [f'Treino {i} (s)',f'Inferência lote {i} (µs/amostra)']
    timing=[]
    for model in [r['model'] for r in latest_rows]:
        row=[model]
        for _,rs in same:
            r=next(r for r in rs if r['model']==model)
            row += [f'{float(r["fit_s"]):.4f}',f'{float(r["predict_us_per_sample"]):.3f}']
        timing.append(row)
    lines+=table(columns,timing)
    lines+=['']+[f'- Medição {i}: `{p.name}`.' for i,(p,_) in enumerate(same,1)]
    lines+=['','As execuções reutilizam o mesmo dataset, parâmetros e código registrados; a partição tem seed fixa. Não são duas validações independentes de generalização. Tempos são medições pontuais, sem aquecimento e protocolo de benchmark registrado; variações não justificam um ranking definitivo de eficiência.','',
            '## Conferência do dataset','',f'SHA256 registrado: `{source_hash}`.']
    if args.dataset.is_file() and hashlib.sha256(args.dataset.read_bytes()).hexdigest()==source_hash:
        data=list(csv.DictReader(args.dataset.open()));classes=sorted({r['Label'] for r in data})
        lines+=['','O hash do CSV local coincide com o usado no servidor. A inspeção local encontrou:', '',
                f'- {len(data)} linhas; '+', '.join(f"{sum(r['Label']==c for r in data)} {c}" for c in classes)+'.',
                f'- {len(data)-len({tuple(r.items()) for r in data})} linhas exatamente duplicadas no CSV completo; isso não exclui outras formas de dependência entre amostras.',
                f"- {sum(float(r['Min Packet Length'])>float(r['Packet Length Mean']) for r in data)} linhas com tamanho mínimo maior que o médio, uma inconsistência física das features.",'',
                '### Faixas que separam as classes','']
        ranges=[]
        for feature in ['Flow Packets/s','Flow Bytes/s','SYN Flag Count','Packet Length Mean']:
            row=[feature]
            for c in classes:
                vs=[float(r[feature]) for r in data if r['Label']==c];row.append(f'{min(vs):.3f} a {max(vs):.3f}')
            ranges.append(row)
        lines+=table(['Feature']+classes,ranges)
        lines+=['','As faixas dessas features não se sobrepõem entre BENIGN e DDoS. Uma regra simples em uma delas já separa as classes no CSV completo; por exemplo, Flow Packets/s > 10000. Isso explica por que acertos perfeitos são compatíveis com a construção fácil do conjunto, sem exigir capacidade de generalização para dados reais. Não houve alteração ou correção silenciosa do CSV.']
    else:lines+=['','CSV local não confere com o hash do servidor; a análise das faixas não foi executada.']
    lines+=['','## Treinamento isolado XGBoost','']
    lines+=table(['Pasta','Hash do modelo'],[[p.name,hashlib.sha256((p/'ddos_model.ubj').read_bytes()).hexdigest()] for p in trainings])
    lines+=['','Os logs de treino ficam nas pastas originais. O treinamento isolado não adiciona um novo classificador à tabela de oito modelos e não substitui automaticamente o modelo carregado pelo daemon.','',
            '## Tentativas e rastreabilidade','']
    lines+=table(['Pasta','Tipo','Estado','Observação'],[[x[k] for k in ['directory','type','status','notes']] for x in attempts])
    figures = {
        'fig7a_metrics.png': args.out / 'fig7a_metrics.png',
        'fig7b_detect_rates.png': args.out / 'fig7b_detect_rates.png',
    }
    if args.out.resolve() == default_out.resolve():
        figures = {
            'fig7a_metrics.png': Path('docs/imagens/4d-metricas-classificacao.png'),
            'fig7b_detect_rates.png': Path('docs/imagens/4d-taxas-deteccao.png'),
        }
    metrics_link = os.path.relpath(figures['fig7a_metrics.png'], args.out)
    rates_link = os.path.relpath(figures['fig7b_detect_rates.png'], args.out)
    lines+=['','Arquivos ausentes podem indicar interrupção ou cópia incompleta. Pelas saídas anteriores da sessão, as tentativas fig7-real-r1 falharam porque Syn.csv não existia; os diretórios sozinhos não comprovam a causa de todas as falhas.','',
            '## Gráficos da avaliação mais recente','',
            f'![Métricas dos oito modelos]({metrics_link})','',
            f'![Taxas de detecção por classe]({rates_link})','',
            '## Conclusão e próximos passos','',
            'O 4D funcionou como validação do pipeline offline com o CSV sintético do repositório. O empate em 100% não demonstra superioridade do XGBoost nem reproduz a classificação com os dados reais/estendidos do artigo. Não avalia captura, bloqueio de IPs ou desempenho do sistema integrado.', '',
            'Para avançar, corrigir e identificar a construção dos dados sintéticos, testar classes com sobreposição e depois avaliar dados reais com partições independentes por captura/dia/origem. Não usar a acurácia atual como evidência de eficácia em produção. Para os tempos, usar repetições e um protocolo específico de inferência.', '',
            'CSV detalhado: [rodadas.csv](rodadas.csv). Inventário de tentativas: [tentativas.csv](tentativas.csv). Metadados, hashes, modelos e logs originais permanecem em results-servidor/target.', '']
    for name, destination in figures.items():
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(latest / name, destination)
    (args.out/'comparacao.md').write_text('\n'.join(lines))
    print(f'Relatório: {args.out}/comparacao.md; {len(models)} linhas de métricas verificadas.')


if __name__=='__main__':main()
