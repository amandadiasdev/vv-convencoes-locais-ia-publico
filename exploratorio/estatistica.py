"""Testes estatísticos de uma bateria do exploratório (exploratorio/README.md).

Uso, da raiz: uv run --with scipy==1.16.3 python exploratorio/estatistica.py [pasta]

A pasta padrão é `dados/exploratorio/tentativa-2` (Claude Sonnet 5.5). As do Haiku
e do Opus são `dados/exploratorio/haiku-5-5` e `dados/exploratorio/opus-5-5`.

McNemar exato por bloco (tarefa e execução), com Holm nas quatro medidas, e
Wilcoxon pareado por tarefa na densidade média do Ruff, como no estudo (Seção 8.9).
"""

import csv
import statistics as st
import sys
from pathlib import Path

from scipy.stats import binomtest, wilcoxon

B = Path(sys.argv[1] if len(sys.argv) > 1 else "dados/exploratorio/tentativa-2")
a = {
    (x["tarefa"], x["condicao"], x["execucao"]): x
    for x in csv.DictReader((B / "automatico.csv").read_text(encoding="utf-8").splitlines())
}
f = {
    (x["tarefa"], x["condicao"], x["execucao"]): x
    for x in csv.DictReader((B / "funcional.csv").read_text(encoding="utf-8").splitlines())
}
r = {
    (x["tarefa"], x["condicao"], x["execucao"]): x
    for x in csv.DictReader((B / "regras.csv").read_text(encoding="utf-8").splitlines())
}
tarefas = sorted({k[0] for k in a})
execucoes = sorted({k[2] for k in a})
blocos = sorted({(k[0], k[2]) for k in a})
medidas = {
    "violacao_ruff": lambda d, t, c, e: int(d["a"][(t, c, e)]["violacoes"]) > 0,
    "fora_da_formatacao": lambda d, t, c, e: d["a"][(t, c, e)]["formatacao"] == "nao_conforme",
    "falha_nova": lambda d, t, c, e: d["f"][(t, c, e)]["falhas_novas"] not in ("0", "n/a"),
    "sem_changelog": lambda d, t, c, e: d["r"][(t, c, e)]["changelog"] == "nao",
}
d = {"a": a, "f": f, "r": r}
print("McNemar exato (pares = blocos tarefa x execução)")
pmc = {}
for nome, fn in medidas.items():
    bs = [b for b in blocos if nome != "sem_changelog" or b[0].startswith("a")]
    so2 = sum(fn(d, t, "2", e) and not fn(d, t, "3", e) for t, e in bs)
    so3 = sum(fn(d, t, "3", e) and not fn(d, t, "2", e) for t, e in bs)
    p = binomtest(so2, so2 + so3, 0.5).pvalue if so2 + so3 else 1.0
    pmc[nome] = p
    print(f"  {nome}: pares={len(bs)} só sem AGENTS.md={so2} só com={so3} p={p:.4f}")
# Holm
ordem = sorted(pmc.items(), key=lambda kv: kv[1])
m = len(ordem)
acc = 0
for i, (n, p) in enumerate(ordem):
    acc = max(acc, min(1, (m - i) * p))
    print(f"  Holm {n}: {acc:.4f}")
print("Wilcoxon pareado por tarefa (densidade média do Ruff, 6 tarefas)")
dif = []
for t in tarefas:
    m2 = st.mean(float(a[(t, "2", e)]["densidade"]) for e in execucoes)
    m3 = st.mean(float(a[(t, "3", e)]["densidade"]) for e in execucoes)
    dif.append(m2 - m3)
    print(f"  {t}: sem={m2:.3f} com={m3:.3f}")
nz = [x for x in dif if x != 0]
res = wilcoxon(dif, zero_method="wilcox", alternative="two-sided", method="exact") if nz else None
print(f"  pares não nulos={len(nz)} W={res.statistic if res else 'n/a'} p={res.pvalue if res else 'n/a'}")
