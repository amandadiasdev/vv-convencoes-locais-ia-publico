# Coleta do estudo com um comando só (protocolo, Seção 24).
#
# De qualquer pasta, com -C apontando para o repositório:
#   make -C "<pasta do repositório>" piloto
#   make -C "<pasta do repositório>" bloco BLOCOS=3
#
# Variáveis: AGENTE (claude-code ou antigravity), EXECUTOR (P4, P5 ou P6),
# SAIDA, BLOCOS, TAREFA e EXECUCAO (bloco pedido), e OPCOES (opções a mais do
# scripts/rodar_bloco.py, por exemplo OPCOES=--perguntar-cota).

AGENTE ?= claude-code
EXECUTOR ?= P4
SAIDA ?= dados/brutos
BLOCOS ?= 1
PY ?= python3
PEDIDO = $(if $(TAREFA),--tarefa $(TAREFA) --execucao $(EXECUCAO))

.PHONY: ajuda bloco piloto situacao situacao-piloto medir medir-piloto enunciados testes

ajuda:
	@echo "make bloco      roda o próximo bloco da ordem sorteada (BLOCOS=n para vários)"
	@echo "make piloto     roda o bloco a-1, execução 1, em dados/piloto"
	@echo "make situacao   mostra a coleta do agente em dados/brutos"
	@echo "make situacao-piloto   mostra o piloto"
	@echo "make medir      mede (Ruff e suíte) as execuções válidas ainda sem medida"
	@echo "make medir-piloto      mede o piloto, com os CSV em dados/piloto"
	@echo "make enunciados gera os enunciados em /var/tmp/vv-enunciados"
	@echo "make testes     roda a suíte dos scripts"
	@echo "Agente atual: AGENTE=$(AGENTE) EXECUTOR=$(EXECUTOR)"

bloco:
	$(PY) scripts/rodar_bloco.py --agente $(AGENTE) --executor $(EXECUTOR) --saida $(SAIDA) --blocos $(BLOCOS) $(PEDIDO) $(OPCOES)

piloto:
	$(MAKE) bloco SAIDA=dados/piloto TAREFA=a-1 EXECUCAO=1

situacao:
	$(PY) scripts/situacao_coleta.py --agente $(AGENTE) --brutos $(SAIDA)

situacao-piloto:
	$(MAKE) situacao SAIDA=dados/piloto

medir:
	$(PY) scripts/medir.py --brutos $(SAIDA) $(OPCOES)

medir-piloto:
	$(PY) scripts/medir.py --brutos dados/piloto --automatico dados/piloto/automatico.csv --funcional dados/piloto/funcional.csv $(OPCOES)

enunciados:
	$(PY) scripts/gerar_enunciados.py

testes:
	uv run --with pytest --with ruff --with numpy==2.3.5 --with scipy==1.16.3 \
	  --with statsmodels==0.14.6 --with scikit-learn==1.7.2 --with pandas==2.3.3 \
	  --with jinja2==3.1.6 --with matplotlib==3.10.7 \
	  python -m pytest scripts/tests -q -p no:cacheprovider
