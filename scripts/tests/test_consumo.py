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


def evento_de_cota(cinco: float, sete: float) -> dict:
    janelas = {"five_hour": {"utilization": cinco}, "seven_day": {"utilization": sete}}
    return {"type": "rate_limit_event", "rate_limit_info": {"status": "allowed", "unifiedWindows": janelas}}


def test_cota_le_primeira_e_ultima_leitura_do_trace() -> None:
    objetos = [evento_de_cota(0.77, 0.18), {"type": "assistant"}, evento_de_cota(0.78, 0.19), FINAL_DO_CLAUDE]
    cota = consumo.cota_da_sessao(objetos)
    assert cota == {
        "primeira": {"cinco_horas": 0.77, "sete_dias": 0.18},
        "ultima": {"cinco_horas": 0.78, "sete_dias": 0.19},
        "leituras": 2,
    }
    assert consumo.texto_da_cota(cota) == "5 h 77%, semana 18% (início da sessão)"


def test_trace_sem_evento_de_cota_fica_none() -> None:
    assert consumo.cota_da_sessao([FINAL_DO_CLAUDE]) is None
    assert consumo.texto_da_cota(None) == "não informada pelo agente"
