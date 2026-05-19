import argparse
import os
import json
import pandas as pd
import numpy as np


def generate_metrics(df):
    df['entry_time'] = pd.to_datetime(df['entry_time'])
    df['exit_time'] = pd.to_datetime(df['exit_time'])

    metrics = {}

    # 1. Métricas de Tráfego Globais
    unique_visitors = df.groupby('visit_date')['person_id'].nunique()
    metrics['trafego_diario'] = unique_visitors.to_dict()
    metrics['total_visitantes_semana'] = int(unique_visitors.sum())

    visitors_per_hour = df.groupby('hour_of_day')['person_id'].nunique()
    metrics['distribuicao_horaria'] = visitors_per_hour.to_dict()

    # Tempo médio de visita à loja (entrada na primeira zona até saída na última)
    store_visits = df.groupby('person_id').agg(
        start=('entry_time', 'min'),
        end=('exit_time', 'max')
    )
    store_visits['duration'] = (store_visits['end'] - store_visits['start']).dt.total_seconds()
    metrics['tempo_medio_loja_minutos'] = round(store_visits['duration'].mean() / 60.0, 2)

    # 2. Métricas por Zona
    zone_metrics = {}
    for zone, group in df.groupby('zone_id'):
        v_totais = group['person_id'].nunique()
        v_linger = group[group['dwell_s'] > 0]['person_id'].nunique()
        zone_metrics[zone] = {
            'visitantes_unicos': int(v_totais),
            'dwell_time_medio_s': round(group[group['dwell_s'] > 0]['dwell_s'].mean(), 1) if v_linger > 0 else 0,
            'taxa_paragem': round(v_linger / v_totais, 2) if v_totais > 0 else 0
        }
    metrics['metricas_por_zona'] = zone_metrics

    # Sequências mais frequentes (Pares de transição)
    df_sorted = df.sort_values(['person_id', 'entry_time'])
    df_sorted['next_zone'] = df_sorted.groupby('person_id')['zone_id'].shift(-1)
    transitions = df_sorted.dropna(subset=['next_zone'])
    seqs = transitions.groupby(['zone_id', 'next_zone']).size().reset_index(name='count')
    top_seqs = seqs.sort_values('count', ascending=False).head(10)
    metrics['top_sequencias'] = [f"{r['zone_id']} -> {r['next_zone']} ({r['count']}x)" for _, r in top_seqs.iterrows()]

    # 3. Funil de Cliente
    entraram = df[df['zone_id'].str.startswith('Z_E')]['person_id'].unique()
    chegaram_caixa = df[df['zone_id'].str.startswith('Z_C')]['person_id'].unique()
    nao_converteram = set(entraram) - set(chegaram_caixa)

    metrics['funil'] = {
        'entraram_loja': len(entraram),
        'chegaram_caixa': len(chegaram_caixa),
        'taxa_conversao_caixa': round(len(chegaram_caixa) / len(entraram), 2) if len(entraram) > 0 else 0
    }

    # Perfil dos não convertidos
    df_nc = df[df['person_id'].isin(nao_converteram)].drop_duplicates('person_id')
    metrics['perfil_abandonos'] = {
        'genero': df_nc['gender'].value_counts().to_dict(),
        'idade': df_nc['age_range'].value_counts().to_dict()
    }

    # 4. Deteção de Anomalias (Dia 7 vs Dias 1-6)
    # Assumimos que as datas cobrem seg a dom ordenados
    datas_ordenadas = sorted(df['visit_date'].unique())
    dias_normais = datas_ordenadas[:6]
    dia_alvo = datas_ordenadas[6] if len(datas_ordenadas) > 6 else datas_ordenadas[-1]

    trafego_h_z = df.groupby(['visit_date', 'hour_of_day', 'zone_id'])['person_id'].nunique().reset_index(
        name='visitors')
    normais_df = trafego_h_z[trafego_h_z['visit_date'].isin(dias_normais)]
    stats = normais_df.groupby(['hour_of_day', 'zone_id'])['visitors'].agg(['mean', 'std']).reset_index()
    stats['std'] = stats['std'].fillna(0)

    alvo_df = trafego_h_z[trafego_h_z['visit_date'] == dia_alvo]
    anomalias = []

    for _, row in alvo_df.iterrows():
        h, z, v = row['hour_of_day'], row['zone_id'], row['visitors']
        stat_row = stats[(stats['hour_of_day'] == h) & (stats['zone_id'] == z)]
        if not stat_row.empty:
            media = stat_row['mean'].values[0]
            desvio = stat_row['std'].values[0]
            # Limite de desvio > 2.0 sigma
            threshold = 2.0 if desvio > 0 else 5.0
            if abs(v - media) > threshold * desvio and abs(v - media) > 10:  # margem de volume mínimo
                anomalias.append({
                    'hora': int(h),
                    'zona': z,
                    'visitantes_domingo': int(v),
                    'media_semanal': round(media, 1),
                    'desvio_padrao': round(desvio, 1),
                    'tipo': 'Excesso' if v > media else 'Quebra'
                })
    metrics['anomalias_detetadas'] = anomalias

    return metrics


def main():
    parser = argparse.ArgumentParser(description="Analytics Engine")
    parser.add_argument('--input', required=True, help="Path to journeys.csv")
    parser.add_argument('--output', default='output/metrics.json', help="Path to metrics.json")
    args = parser.parse_args()

    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    df = pd.read_csv(args.input)

    print("A computar métricas analíticas...")
    metrics = generate_metrics(df)

    with open(args.output, 'w', encoding='utf-8') as f:
        json.dump(metrics, f, indent=4, ensure_ascii=False)
    print(f"Métricas agregadas salvas em {args.output}")


if __name__ == '__main__':
    main()
