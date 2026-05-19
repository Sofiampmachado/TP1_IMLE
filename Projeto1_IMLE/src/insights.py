import argparse
import os
import json
import requests
import re


def load_prompt(strategy_name):
    path = f"prompts/{strategy_name}.txt"
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f:
            return f.read()
    return ""


def clean_json_response(text):
    """Garante que extraímos apenas o bloco JSON retornado pelo LLM."""
    match = re.search(r'\{.*\}', text, re.DOTALL)
    if match:
        return match.group(0)
    return text


def query_ollama(prompt, data_json, model="llama3.1:8b"):
    url = "http://localhost:11434/api/generate"
    full_prompt = f"{prompt}\n\nDADOS ANALÍTICOS (JSON):\n{json.dumps(data_json, ensure_ascii=False)}\n\nGera o JSON estruturado agora:"

    payload = {
        "model": model,
        "prompt": full_prompt,
        "stream": False,
        "format": "json",  # Força a saída JSON no Ollama
        "options": {"temperature": 0.0}
    }

    try:
        response = requests.post(url, json=payload, timeout=120)
        response.raise_for_status()
        res_text = response.json().get("response", "{}")
        return json.loads(clean_json_response(res_text))
    except Exception as e:
        print(f"Erro na comunicação com Ollama: {e}")
        # Retorno de salvaguarda estruturado
        return {"insights": [], "resumo_executivo": ["Erro ao gerar insights com LLM."]}


def main():
    parser = argparse.ArgumentParser(description="LLM Insights Generator")
    parser.add_argument('--input', required=True, help="Path to metrics.json")
    parser.add_argument('--output', default='output/insights.json', help="Path to insights.json")
    parser.add_argument('--strategy', default='strategy_b_fewshot', help="Prompt strategy file name")
    args = parser.parse_args()

    os.makedirs(os.path.dirname(args.output), exist_ok=True)

    with open(args.input, 'r', encoding='utf-8') as f:
        metrics = json.load(f)

    prompt_template = load_prompt(args.strategy)
    if not prompt_template:
        # Prompt de fallback embutido garantindo a estrutura
        prompt_template = """Atuas como um analista de retalho. Analisa os dados JSON e gera insights no formato exato:
        {"insights": [{"id": "INS_001", "categoria": "trafego", "titulo": "...", "observacao": "...", "implicacao": "...", "recomendacao": "...", "urgencia": "imediata", "confianca": 0.9}], "resumo_executivo": ["..."]}"""

    print(f"A invocar LLM local com a estratégia '{args.strategy}'...")
    insights_output = query_ollama(prompt_template, metrics)

    with open(args.output, 'w', encoding='utf-8') as f:
        json.dump(insights_output, f, indent=4, ensure_ascii=False)
    print(f"Insights inteligentes gerados em {args.output}")


if __name__ == '__main__':
    main()