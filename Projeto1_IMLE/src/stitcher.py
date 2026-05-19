import argparse
import os
import json
import pandas as pd
from datetime import datetime


def load_zones(zones_path):
    if os.path.exists(zones_path):
        with open(zones_path, 'r', encoding='utf-8') as f:
            return json.load(f).get('zones', {})
    return {}


def build_zone_visits(events_df):
    """Fase 1.1: Agrupar entry, linger e exit na mesma zona."""
    open_visits = {}
    completed_visits = []

    for idx, row in events_df.iterrows():
        zone = row['zone_id']
        etype = row['event_type'].strip().lower()
        tstamp = row['timestamp']
        gender = row['gender']
        age = row['age_range']

        if zone not in open_visits:
            open_visits[zone] = []

        if etype == 'entry':
            open_visits[zone].append({
                'entry_time': tstamp,
                'gender': gender,
                'age_range': age,
                'duration_s': 0
            })
        elif etype == 'linger':
            # Associar à entrada aberta mais antiga compatível demograficamente
            for v in open_visits[zone]:
                if v['gender'] == gender and v['age_range'] == age and v['duration_s'] == 0:
                    v['duration_s'] = int(row['duration_s'])
                    break
        elif etype == 'exit':
            # Fechar a visita
            for i, v in enumerate(open_visits[zone]):
                if v['gender'] == gender and v['age_range'] == age:
                    visit = open_visits[zone].pop(i)
                    dwell = int((tstamp - visit['entry_time']).total_seconds())
                    # Usar a duração do linger se disponível e consistente
                    if visit['duration_s'] > 0:
                        dwell = max(dwell, visit['duration_s'])

                    completed_visits.append({
                        'zone_id': zone,
                        'entry_time': visit['entry_time'],
                        'exit_time': tstamp,
                        'dwell_s': dwell,
                        'gender': gender,
                        'age_range': age
                    })
                    break
    return pd.DataFrame(completed_visits)


def stitch_trajectories(visits_df, zones_meta):
    """Fase 1.2: Associar visitas a zonas a person_ids sintéticos."""
    visits_df = visits_df.sort_values('entry_time').reset_index(drop=True)

    active_persons = []  # Guarda os estados finais das trajetórias ativas
    journeys = []
    person_counter = 1

    for _, visit in visits_df.iterrows():
        best_candidate_idx = -1
        min_gap = float('inf')

        # Filtrar pessoas ativas que já saíram antes desta entrada (Consistência Temporal)
        for idx, person in enumerate(active_persons):
            gap = (visit['entry_time'] - person['last_exit_time']).total_seconds()

            # Condições de associação: gap >= 0, gap <= 300s (5 min) e atributos consistentes
            if 0 <= gap <= 300 and person['gender'] == visit['gender'] and person['age_range'] == visit['age_range']:
                # Verificar adjacência física se dados de zona existirem
                walk_time = 0
                if zones_meta and person['last_zone'] in zones_meta:
                    walk_time = zones_meta[person['last_zone']].get('walk_seconds', {}).get(visit['zone_id'], 0)

                # Se o gap respeitar o tempo mínimo de caminhada (ou margem tolerável)
                if gap >= (walk_time - 5):
                    if gap < min_gap:
                        min_gap = gap
                        best_candidate_idx = idx

        if best_candidate_idx != -1:
            # Associar à trajetória existente
            pid = active_persons[best_candidate_idx]['person_id']
            active_persons[best_candidate_idx]['last_exit_time'] = visit['exit_time']
            active_persons[best_candidate_idx]['last_zone'] = visit['zone_id']
        else:
            # Criar novo visitante sintético
            pid = f"P_{person_counter:04d}"
            person_counter += 1
            active_persons.append({
                'person_id': pid,
                'last_exit_time': visit['exit_time'],
                'last_zone': visit['zone_id'],
                'gender': visit['gender'],
                'age_range': visit['age_range']
            })

        journeys.append({
            'person_id': pid,
            'zone_id': visit['zone_id'],
            'entry_time': visit['entry_time'],
            'exit_time': visit['exit_time'],
            'dwell_s': visit['dwell_s'],
            'gender': visit['gender'],
            'age_range': visit['age_range'],
            'visit_date': visit['entry_time'].strftime('%Y-%m-%d'),
            'hour_of_day': visit['entry_time'].hour
        })

        # Limpar trajetórias inativas há mais de 5 minutos para otimizar memória
        current_time = visit['entry_time']
        active_persons = [p for p in active_persons if (current_time - p['last_exit_time']).total_seconds() <= 300]

    return pd.DataFrame(journeys)


def main():
    parser = argparse.ArgumentParser(description="Stitcher: Raw Events to Journeys")
    parser.add_argument('--input', required=True, help="Path to events.csv")
    parser.add_argument('--output', default='output/journeys.csv', help="Path to output journeys.csv")
    args = parser.parse_args()

    os.makedirs(os.path.dirname(args.output), exist_ok=True)

    print("A carregar dataset de eventos...")
    df = pd.read_csv(args.input)
    df['timestamp'] = pd.to_datetime(df['timestamp'])

    zones_meta = load_zones('data/zones.json')

    print("A processar visitas intra-zona...")
    visits_df = build_zone_visits(df)

    print("A reconstruir trajetórias globais (Stitching)...")
    journeys_df = stitch_trajectories(visits_df, zones_meta)

    journeys_df.to_csv(args.output, index=False)
    print(f"Sucesso! {len(journeys_df)} visitas guardadas em {args.output}")


if __name__ == '__main__':
    main()