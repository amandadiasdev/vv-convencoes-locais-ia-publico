"""Testes de `scripts/consumo.py`, com traces montados à mão."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import consumo

FINAL_DO_CLAUDE = {
    "type": "result",
    "num_turns": 14,
    "total_cost_usd": 0.2730004,
    "usage": {
        "input_tokens": 24,
        "output_tokens": 8105,
        "cache_creation_input_tokens": 36237,
        "cache_read_input_tokens": 469544,
        "output_tokens_details": {"thinking_tokens": 1111},
    },
}


def test_claude_code_le_o_ultimo_evento_result() -> None:
    lido = consumo.consumo_da_sessao("claude-code", [{"type": "system"}, FINAL_DO_CLAUDE])
    assert lido == {
        "entrada": 24,
        "saida": 8105,
        "cache_escrita": 36237,
        "cache_leitura": 469544,
        "total": 24 + 8105 + 36237 + 469544,
        "raciocinio": 1111,
        "custo_usd_tabela": 0.2730004,
        "turnos": 14,
    }
    assert consumo.texto_do_consumo(lido) == "513.910 no total, 8.105 de saída (US$ 0.27 pela tabela da API)"


def test_trace_sem_consumo_fica_none() -> None:
    assert consumo.consumo_da_sessao("claude-code", [{"type": "system"}]) is None
    assert consumo.consumo_da_sessao("antigravity", [{"step": 1}]) is None
    assert consumo.texto_do_consumo(None) == "não informado pelo agente"


def test_antigravity_guarda_a_ultima_contagem_do_trace() -> None:
    objetos = [{"usageMetadata": {"totalTokenCount": 10}}, {"x": {"usageMetadata": {"totalTokenCount": 30}}}]
    lido = consumo.consumo_da_sessao("antigravity", objetos)
    assert lido == {"campos_do_trace": {"totalTokenCount": 30}}
    assert consumo.texto_do_consumo(lido) == "totalTokenCount 30"
