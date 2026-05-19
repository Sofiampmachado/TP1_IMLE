import argparse
import os
import json


def generate_markdown(insights_data):
    """Módulo 4: Gera relatório legível para gestão a partir do JSON de insights."""
    resumo = insights_data.get("resumo_executivo", [])
    if isinstance(resumo, str):
        resumo = [resumo]

    insights = insights_data.get("insights", [])

    # Categorizar insights para injeção nas secções
    trafego_ins = [i for i in insights if "trafego" in i.get("categoria", "").lower()]
    zonas_ins = [i for i in insights if "zona" in i.get("categoria", "").lower()]
    funil_ins = [i for i in insights if "funil" in i.get("categoria", "").lower()]
    anomalias_ins = [i for i in insights if "anomalia" in i.get("categoria", "").lower()]

    # Ordenar por urgência para as recomendações finais
    urgencia_map = {"imediata": 1, "esta_semana": 2, "proximo_mes": 3}
    recs_ordenadas = sorted(insights, key=lambda x: urgencia_map.get(x.get("urgencia", "").lower(), 4))

    md = []
    md.append("# 📊 Relatório Semanal de Operação e Inteligência de Retalho\n")

    # 1. Resumo Executivo
    md.append("## 1. Resumo Executivo\n")
    for bullet in resumo[:3]:  # Máx 3 bullets
        md.append(f"* {bullet}")
    md.append("\n---\n")

    # 2. Performance de Tráfego
    md.append("## 2. Performance de Tráfego\n")
    if trafego_ins:
        for ins in trafego_ins:
            md.append(f"### {ins.get('titulo', 'Análise de Tráfego')}\n")
            md.append(f"**Observação:** {ins.get('observacao', '')}\n")
            md.append(f"**Impacto Operacional:** {ins.get('implicacao', '')}\n")
    else:
        md.append("Os padrões de afluência mantiveram-se dentro das médias normais da estrutura comercial.\n")
    md.append("\n---\n")

    # 3. Análise de Zonas
    md.append("## 3. Análise de Zonas Críticas\n")
    if zonas_ins:
        for ins in zonas_ins:
            md.append(f"### {ins.get('titulo', 'Zona em Destaque')}\n")
            md.append(f"* **Cenário Identificado:** {ins.get('observacao', '')}\n")
            md.append(f"* **Causa Provável:** {ins.get('implicacao', '')}\n")
            md.append(f"* **Ação Proposta:** {ins.get('recomendacao', '')}\n")
    else:
        md.append("Não foram detetados estrangulamentos ou quebras severas de atratividade nas secções.\n")
    md.append("\n---\n")

    # 4. Funil de Clientes
    md.append("## 4. Eficiência do Funil e Conversão\n")
    if funil_ins:
        for ins in funil_ins:
            md.append(f"### {ins.get('titulo', 'Conversão de Checkout')}\n")
            md.append(f"{ins.get('observacao', '')} Isto traduz-se operacionalmente em: {ins.get('implicacao', '')}\n")
    else:
        md.append("O fluxo desde a entrada até às caixas registadoras seguiu a taxa de retenção esperada.\n")
    md.append("\n---\n")

    # 5. Anomalias da Semana
    md.append("## 5. Alertas e Anomalias Detetadas\n")
    if anomalias_ins:
        for ins in anomalias_ins:
            md.append(f"### ⚠️ {ins.get('titulo', 'Desvio Comportamental')}\n")
            md.append(f"* **Evidência:** {ins.get('observacao', '')}\n")
            md.append(f"* **Diagnóstico:** {ins.get('implicacao', '')}\n")
            md.append(f"* **Resposta Exigida:** {ins.get('recomendacao', '')}\n")
    else:
        md.append("Nenhum desvio estatístico de tráfego superior a 2 desvios padrões foi validado no fecho semanal.\n")
    md.append("\n---\n")

    # 6. Plano de Ação
    md.append("## 6. Plano de Ação para a Próxima Semana\n")
    md.append("Ações ordenadas por grau de prioridade operacional:\n")

    count = 1
    for ins in recs_ordenadas[:5]:  # Máximo 5 ações
        rec = ins.get('recomendacao', '').strip()
        if rec:
            urg = ins.get('urgencia', 'Normal').upper()
            md.append(f"**{count}. [{urg}]** {rec} *(Ref: {ins.get('id', '')})*\n")
            count += 1

    return "\n".join(md)


def main():
    parser = argparse.ArgumentParser(description="Markdown Report Builder")
    parser.add_argument('--input', required=True, help="Path to insights.json")
    parser.add_argument('--output', default='output/weekly_report.md', help="Path to weekly_report.md")
    args = parser.parse_args()

    os.makedirs(os.path.dirname(args.output), exist_ok=True)

    with open(args.input, 'r', encoding='utf-8') as f:
        insights_data = json.load(f)

    print("A compilar briefing executivo para a gestão...")
    markdown_content = generate_markdown(insights_data)

    with open(args.output, 'w', encoding='utf-8') as f:
        f.write(markdown_content)
    print(f"Relatório de Gestão concluído com sucesso em {args.output}")


if __name__ == '__main__':
    main()
