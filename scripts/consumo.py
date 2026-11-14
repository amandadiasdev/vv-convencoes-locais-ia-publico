"""Consumo de tokens de uma sessão, lido do trace que o próprio agente grava.

O `executar.py` chama `consumo_da_sessao` depois da sessão e guarda o resultado no
campo `consumo` do `metadados.json`. Nenhum comando extra roda antes ou depois da
sessão, porque os dois agentes contam o consumo no próprio trace.

- **Claude Code.** O último evento `result` do `stream-json` traz `usage` (tokens
  de entrada, de saída, de escrita e de leitura do cache e de raciocínio),
  `total_cost_usd` (o custo pela tabela de preços da API, que não é cobrado num
  plano de assinatura) e `num_turns`.
- **Antigravity.** O formato não foi conferido num trace real. A função guarda o
  último objeto do trace com contagens de tokens (chaves com `token` no nome e
  valor inteiro), sem renomear as chaves. O piloto da P6 confere o que aparece.

Quando o trace não traz nada, o campo fica `None`.

A cota do plano vem do mesmo trace. No Claude Code, o `stream-json` traz um evento
`rate_limit_event` no início da sessão, com a fração já usada da janela de 5
horas e da semana (`unifiedWindows.five_hour.utilization` e
`seven_day.utilization`, de 0 a 1, conferidos no piloto de 14/11/2026).
`cota_da_sessao` guarda a primeira e a última leitura no campo `cota` do
`metadados.json`. No Antigravity, o campo fica `None` até alguém achar o
equivalente no trace.
"""

JANELAS = (("cinco_horas", "five_hour"), ("sete_dias", "seven_day"))

CAMPOS_DO_CLAUDE = {
    "entrada": "input_tokens",
    "saida": "output_tokens",
    "cache_escrita": "cache_creation_input_tokens",
    "cache_leitura": "cache_read_input_tokens",
}


def _do_claude(objetos: list) -> dict | None:
    finais = [o for o in objetos if isinstance(o, dict) and o.get("type") == "result"]
    if not finais:
        return None
    fim = finais[-1]
    uso = fim.get("usage") or {}
    consumo = {nome: uso.get(chave) for nome, chave in CAMPOS_DO_CLAUDE.items()}
    # Os tokens de raciocínio já estão dentro dos de saída, e não entram de novo no total.
    consumo["total"] = sum(valor for valor in consumo.values() if isinstance(valor, int))
    consumo["raciocinio"] = (uso.get("output_tokens_details") or {}).get("thinking_tokens")
    consumo["custo_usd_tabela"] = fim.get("total_cost_usd")
    consumo["turnos"] = fim.get("num_turns")
    return consumo


def _contagens(no, achados: list[dict]) -> None:
    if isinstance(no, dict):
        contagem = {k: v for k, v in no.items() if "token" in k.lower() and isinstance(v, int)}
        if contagem:
            achados.append(contagem)
        filhos = no.values()
    else:
        filhos = no if isinstance(no, list) else []
    for filho in filhos:
        _contagens(filho, achados)


def _do_antigravity(objetos: list) -> dict | None:
    achados: list[dict] = []
    _contagens(objetos, achados)
    return {"campos_do_trace": achados[-1]} if achados else None


def consumo_da_sessao(agente: str, objetos: list) -> dict | None:
    """Tokens da sessão, pelo trace do agente, ou `None` quando o trace não informa."""
    return _do_claude(objetos) if agente == "claude-code" else _do_antigravity(objetos)


def milhar(numero: int) -> str:
    """Número com ponto de milhar, como se escreve em português."""
    return f"{numero:,}".replace(",", ".")


def texto_do_consumo(consumo: dict | None) -> str:
    """Uma linha para o resumo do terminal."""
    if not consumo:
        return "não informado pelo agente"
    if "total" not in consumo:
        return ", ".join(f"{chave} {valor}" for chave, valor in consumo["campos_do_trace"].items())
    texto = f"{milhar(consumo['total'])} no total, {milhar(consumo['saida'] or 0)} de saída"
    if consumo.get("custo_usd_tabela") is not None:
        texto += f" (US$ {consumo['custo_usd_tabela']:.2f} pela tabela da API)"
    return texto


def leituras_de_cota(objetos: list) -> list[dict]:
    """Cada `rate_limit_event` do trace, com a fração usada de cada janela."""
    leituras = []
    for objeto in objetos:
        if not (isinstance(objeto, dict) and objeto.get("type") == "rate_limit_event"):
            continue
        janelas = (objeto.get("rate_limit_info") or {}).get("unifiedWindows") or {}
        leituras.append({nome: (janelas.get(chave) or {}).get("utilization") for nome, chave in JANELAS})
    return leituras


def cota_da_sessao(objetos: list) -> dict | None:
    """Primeira e última leitura da cota na sessão, ou `None` quando o trace não traz."""
    leituras = leituras_de_cota(objetos)
    if not leituras:
        return None
    return {"primeira": leituras[0], "ultima": leituras[-1], "leituras": len(leituras)}


def porcentagem(fracao: float | None) -> str:
    return "?" if fracao is None else f"{fracao * 100:.0f}%"


def texto_da_cota(cota: dict | None) -> str:
    """Uma linha para o resumo do terminal, com a leitura do início da sessão."""
    if not cota:
        return "não informada pelo agente"
    primeira = cota["primeira"]
    return f"5 h {porcentagem(primeira['cinco_horas'])}, semana {porcentagem(primeira['sete_dias'])} (início da sessão)"
