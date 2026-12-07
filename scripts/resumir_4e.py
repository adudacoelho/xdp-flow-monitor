#!/usr/bin/env python3
"""Resume a validação IV-E/Figura 8; mantém a Tabela II como não executada."""
import argparse
import csv
import json
import re
from pathlib import Path
from resumir_4b import read, epoch, params, samples, avg, fmt


def table(rows,columns):
    return ['| '+' | '.join(v for k,v in columns)+' |','|'+'---|'*len(columns)]+[
        '| '+' | '.join(fmt(r.get(k)).replace('\n',' ') for k,v in columns)+' |' for r in rows]


def collect(root):
    generators=list((root/'generator').glob('*-traffic-fig8-*'));rows=[];used=set()
    for obs in sorted((root/'target').glob('*-observe-fig8-*')):
        run=obs.name.split('-observe-',1)[1];a,b=epoch(obs/'start-epoch.txt'),epoch(obs/'end-epoch.txt')
        r=dict(observation=obs.name,run=run,mode=params(obs).get('MODE',''),udp_generator='',tcp_generator='',
               status='revisar',sent_pps=None,throughput_gbps=None,retransmits=None,cpu_host_pct=None,
               memory_host_mib=None,cpu_samples=0,memory_samples=0,udp_seconds=None,tcp_seconds=None,
               overlap_seconds=None,tcp_outside_udp_seconds=None,snort_alerts=None,windows=None,
               normal_decisions=None,attack_decisions=None,block_log_entries=None,ml_normal=None,
               xdp_attached=None,notes='')
        issues=[];warnings=[]
        if a is None or b is None:r['notes']='observação sem início/fim';rows.append(r);continue
        selected=[]
        for role,tag in [('udp',run),('tcp',run.replace('-r','-tcp-r'))]:
            candidates=[g for g in generators if g.name.endswith('-traffic-'+tag)
                        and epoch(g/'start-epoch.txt') is not None and a<=epoch(g/'start-epoch.txt')<=b
                        and params(g).get('KIND')==role]
            if len(candidates)!=1:issues.append(f'{role}: associação ausente/ambígua ({len(candidates)})')
            else:selected.append(candidates[0]);r[role+'_generator']=candidates[0].name;used.add(candidates[0].name)
        if len(selected)!=2:r['notes']='; '.join(issues);rows.append(r);continue
        u,t=selected;us,ue=epoch(u/'start-epoch.txt'),epoch(u/'end-epoch.txt');ts,te=epoch(t/'start-epoch.txt'),epoch(t/'end-epoch.txt')
        if ue is None or te is None:r['notes']='carga sem fim registrado';rows.append(r);continue
        r.update(udp_seconds=ue-us,tcp_seconds=te-ts,overlap_seconds=max(0,min(ue,te)-max(us,ts)))
        r['tcp_outside_udp_seconds']=max(0,te-ts-r['overlap_seconds'])
        if us<a or ts<a or max(ue,te)>b:issues.append('observação não cobriu as cargas')
        if r['tcp_outside_udp_seconds']>.5:issues.append('parte do TCP fora do ataque UDP')
        if read(obs/'status.txt').strip()!='exit_code=0':issues.append('saída não confirmada como zero')
        if ue-us<float(params(u).get('DURATION',120))-.5:issues.append('UDP terminou antes do previsto')
        cpu=samples(obs/'cpu.txt',us,ue,'%idle',('CPU','all'));mem=samples(obs/'memory.txt',us,ue,'kbmemused')
        r.update(cpu_host_pct=100-avg(cpu) if cpu else None,memory_host_mib=avg(mem)/1024 if mem else None,cpu_samples=len(cpu),memory_samples=len(mem))
        if not cpu or not mem:issues.append('amostras CPU/memória ausentes')
        counts=[re.findall(r'(\d+) packets transmitted',read(f)) for f in u.glob('hping-*.log')]
        if counts and all(counts) and ue>us:r['sent_pps']=sum(int(v[-1]) for v in counts)/(ue-us)
        else:issues.append('estatísticas hping ausentes')
        try:
            data=json.loads(read(t/'iperf.json'))
            if data.get('error'):issues.append('iperf: '+str(data['error']))
            rx=data.get('end',{}).get('sum_received',{})
            if 'bits_per_second' in rx:r['throughput_gbps']=rx['bits_per_second']/1e9
            else:issues.append('throughput ausente')
            if rx.get('seconds',0)<float(params(t).get('DURATION',110))-.5:issues.append('TCP terminou antes do previsto')
            r['retransmits']=data.get('end',{}).get('sum_sent',{}).get('retransmits')
        except ValueError:issues.append('JSON iperf inválido')
        if r['mode']=='snort':
            alerts=obs/'alerts.log'
            if alerts.exists():
                with alerts.open(errors='replace') as f:r['snort_alerts']=sum('[1:1000003:1]' in line for line in f)
            else:issues.append('log de alertas ausente')
            warnings.append('Snort configurado como alert, não bloqueio')
        if r['mode']=='detector-current':
            monitor=read(obs/'monitor.log');ml=read(obs/'ml.log')
            r.update(windows=monitor.count('Janela fechada'),normal_decisions=monitor.count('[Normal]'),
                     attack_decisions=monitor.count('[ATAQUE DETECTADO]'),block_log_entries=monitor.count('[BLOQUEADO]'),
                     ml_normal=sum(line.startswith('[normal]') for line in ml.splitlines()))
            try:r['xdp_attached']=bool(any(x.get('xdp',{}).get('attached') for x in json.loads(read(obs/'xdp-attached.json'))))
            except (ValueError,TypeError):r['xdp_attached']=False
            if not r['xdp_attached']:issues.append('XDP não confirmado')
            if '[ERRO]' in monitor or '[ERRO]' in ml:issues.append('erro no monitor/daemon')
            if not r['attack_decisions']:warnings.append('nenhuma decisão de ataque no log')
            if not r['block_log_entries']:warnings.append('nenhum bloqueio registrado')
        r['status']='revisar' if issues else 'coleta completa'
        r['notes']='; '.join(issues+warnings);rows.append(r)
    return rows,[g.name for g in generators if g.name not in used]


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--results',type=Path,default=Path('testes/testes-chen/results-servidor'))
    ap.add_argument('--out',type=Path,default=Path('docs/testes-chen/tabelas-4e'))
    args=ap.parse_args();rows,missing=collect(args.results)
    if not rows:ap.error('Nenhuma observação fig8 encontrada')
    args.out.mkdir(parents=True,exist_ok=True)
    with (args.out/'rodadas.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    with (args.out/'cargas-sem-par.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['generator']);w.writerows([g] for g in missing)
    lines=['# Avaliação IV-E — sistema completo','',
           'Gerado por `python3 scripts/resumir_4e.py`, usando os resultados locais já baixados. Dados brutos preservados.', '',
           '## Escopo: o que foi e não foi executado','',
           '- **Experimento 1 / Tabela II: não executado.** Não havia PCAP de entrada disponível. Também faltava instrumentação dos tempos de coleta, inferência e filtragem; fornecer uma captura, sozinho, não resolveria essa parte.',
           '- **Experimento 2 / Figura 8: validação preliminar disponível.** Foram encontrados baseline, Snort e detector com carga UDP solicitada de 5000 pps e TCP simultâneo. O CSV detalhado mantém todas as tentativas disponíveis, sem juntar datas ou escolher rodadas silenciosamente.',
           '- As execuções atravessam a meia-noite UTC de 16 para 17/11/2026. Isso não significa automaticamente mudança de configuração. Não há repetições equilibradas nem série de intensidades suficientes para reproduzir a curva do artigo.', '',
           '## Recursos e throughput','',
           '**CPU e memória são do servidor inteiro**, incluindo gerador e outros processos, não do target/detector isoladamente. CPU e memória abaixo usam apenas amostras completas de 1 s durante o UDP. CPU = 100 − %idle das linhas all; memória = kbmemused / 1024.', '',
           'Throughput é o recebido no JSON iperf, referente à transferência TCP inteira. Não foi recalculado para o intervalo sobreposto ao UDP. Portanto, a linha com TCP fora do UDP não é uma referência equivalente para calcular percentuais de queda.', '']
    lines+=table(rows,[('mode','Cenário'),('status','Estado da coleta'),('sent_pps','UDP enviado pps'),('throughput_gbps','TCP Gbit/s'),('retransmits','Retransmissões TCP'),('cpu_host_pct','CPU host %'),('memory_host_mib','Memória host MiB'),('cpu_samples','Amostras CPU')])
    lines+=['','## Sincronização das cargas','',
            'Durações externas calculadas dos arquivos epoch. Incluem inicialização/encerramento das ferramentas; não são tempos individuais de processamento.', '']
    lines+=table(rows,[('mode','Cenário'),('udp_seconds','UDP s'),('tcp_seconds','TCP s'),('overlap_seconds','Sobreposição s'),('tcp_outside_udp_seconds','TCP fora do UDP s'),('notes','Observações')])
    lines+=['','## Detecção e bloqueio','']
    lines+=table(rows,[('mode','Cenário'),('snort_alerts','Alertas Snort SID 1000003'),('windows','Janelas do monitor'),('normal_decisions','Decisões normal'),('attack_decisions','Decisões ataque'),('block_log_entries','Inserções blacklist no log'),('xdp_attached','XDP anexado')])
    lines+=['','O Snort está em modo de alerta: alertas não representam pacotes bloqueados nem taxa de detecção por pacote. O detector apresentou janelas classificadas como normal e não registrou decisão de ataque ou inserção na blacklist nessa passagem. Portanto, **esta execução não demonstrou detecção/bloqueio do UDP flood pelo nosso sistema**.', '',
            'A ausência de decisões de ataque não permite calcular recall válido: não há alinhamento rotulado de cada janela, contadores de cobertura ou ground truth exportado pelo coletor. Não transformar contagens de logs em taxa de acurácia.', '',
            'A quantidade pequena de janelas e taxas de janela inferiores ao envio justificam investigar cobertura: saturação do flow_map por portas variáveis, falhas de exportação e contrato do modelo são hipóteses. Os arquivos atuais não medem as falhas dos mapas/ring buffer para atribuir uma causa.', '',
            '## Leitura dos resultados','',
            '- Nesta passagem o throughput do detector foi maior que o do Snort, mas isso **não comprova maior eficiência de proteção**: o Snort alertou, enquanto o detector não registrou ataques/bloqueios. São comportamentos funcionais diferentes.',
            '- O detector também teve retransmissões TCP. Isso exige investigação de perdas/congestionamento e do próprio pipeline, sem atribuir a causa apenas ao classificador ou à VPN. A VPN transporta o controle SSH; a carga entre containers fica no servidor.',
            '- A diferença de CPU/memória do host não isola o custo de Snort, ML ou XDP. Faltam métricas por processo/container e instrumentação do programa BPF.',
            '- A referência baseline teve uma parte do TCP após o fim do UDP. Sua média mistura condições; não foi usada para calcular percentuais de ganho/perda.',
            '- As taxas observadas de envio não são exatamente os 5000 pps solicitados. Estatísticas hping de ausência de resposta com origem simulada não demonstram descarte pela vítima.', '',
            '## Rastreabilidade','']
    lines+=table(rows,[('observation','Observação target'),('udp_generator','Gerador UDP'),('tcp_generator','Gerador TCP')])
    lines+=['',f'{len(rows)} observações catalogadas; {len(missing)} cargas sem associação única. Se a cópia estiver incompleta, conferir os logs no servidor antes de descartar uma tentativa.', '',
            '## Próximos passos','',
            '1. Repetir a validação baseline com TCP totalmente dentro do intervalo UDP.',
            '2. Validar se todas as origens/fluxos são coletados, exportar contadores de inserção e perdas, verificar contrato de features e procedência do modelo carregado.',
            '3. Demonstrar bloqueio do UDP e preservação do TCP legítimo; acrescentar contadores de descarte e horários de decisões.',
            '4. Separar CPU/memória do host, processos e container; medir custo XDP com instrumentação própria.',
            '5. Só depois executar repetições equilibradas e as outras intensidades. O experimento 1 deve permanecer pendente até obter PCAP e instrumentar os tempos por etapa.', '',
            'Detalhes numéricos: [rodadas.csv](rodadas.csv). Não houve alteração de modelos, datasets ou resultados originais nesta análise.', '']
    (args.out/'comparacao.md').write_text('\n'.join(lines));print(f'Relatório: {args.out}/comparacao.md')


if __name__=='__main__':main()
