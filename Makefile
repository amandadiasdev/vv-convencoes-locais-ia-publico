# Coleta do estudo com um comando só (protocolo, Seção 24).
#
# De qualquer pasta, com -C apontando para o repositório:
#   make -C "<pasta do repositório>" tudo     (testes, preparação, coleta inteira e medidas)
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
# Mais que os 40 blocos de um agente: a coleta roda até acabar.
TODOS_OS_BLOCOS = 40
PY ?= python3
PEDIDO = $(if $(TAREFA),--tarefa $(TAREFA) --execucao $(EXECUCAO))

.PHONY: ajuda tudo preparar coleta piloto-do-zero bloco piloto situacao situacao-piloto medir medir-piloto enunciados testes liberar-unshare exploratorio medir-exploratorio exploratorio-haiku exploratorio-opus

ajuda:
	@echo "make tudo       testes, preparação, coleta inteira do agente e medidas (retoma de onde parou)"
	@echo "make preparar   confere clones, CLI, pacotes e cria os ambientes da suíte"
	@echo "make coleta     preparação, todos os blocos que faltam e medidas"
	@echo "make piloto-do-zero    apaga dados/piloto e roda o piloto e as medidas dele"
	@echo "make bloco      roda o próximo bloco da ordem sorteada (BLOCOS=n para vários)"
	@echo "make piloto     roda o bloco a-1, execução 1, em dados/piloto"
	@echo "make situacao   mostra a coleta do agente em dados/brutos"
	@echo "make situacao-piloto   mostra o piloto"
	@echo "make medir      mede (Ruff e suíte) as execuções válidas ainda sem medida"
	@echo "make medir-piloto      mede o piloto, com os CSV em dados/piloto"
	@echo "make enunciados gera os enunciados em /var/tmp/vv-enunciados"
	@echo "make testes     roda a suíte dos scripts"
	@echo "make exploratorio      seis tarefas grandes, condições 2 e 3, 4 execuções, em dados/exploratorio/tentativa-2 (fora do protocolo)"
	@echo "make medir-exploratorio    mede o exploratório: Ruff, suíte e as três regras"
	@echo "make exploratorio-haiku    a mesma bateria com o Claude Haiku 5.5, em dados/exploratorio/haiku-5-5"
	@echo "make exploratorio-opus     a mesma bateria com o Claude Opus 5.5, em dados/exploratorio/opus-5-5"
	@echo "make liberar-unshare   deixa o unshare -rn da suíte rodar no Ubuntu 24.04+ (pede sudo, uma vez)"
	@echo "Agente atual: AGENTE=$(AGENTE) EXECUTOR=$(EXECUTOR)"

tudo: testes coleta

preparar:
	$(PY) scripts/preparar.py --agente $(AGENTE)

# A medida roda mesmo quando a coleta para no meio (célula parada, Ctrl+C), e o
# código de saída da coleta volta no fim.
coleta: preparar
	$(MAKE) bloco BLOCOS=$(TODOS_OS_BLOCOS); estado=$$?; $(MAKE) medir; exit $$estado

piloto-do-zero: preparar
	rm -rf dados/piloto
	$(MAKE) piloto; estado=$$?; $(MAKE) medir-piloto; exit $$estado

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

liberar-unshare:
	sudo install -m 644 scripts/apparmor/vv-unshare /etc/apparmor.d/vv-unshare
	sudo apparmor_parser -r /etc/apparmor.d/vv-unshare
	unshare -rn true && echo "unshare -rn liberado"

# Teste exploratório, fora do protocolo (exploratorio/README.md): seis tarefas grandes,
# com os mesmos scripts e outra ordem, outras tarefas e outro AGENTS.md.
EXP = exploratorio
EXP_BASE = dados/exploratorio
# Cada tentativa grava numa pasta própria (exploratorio/README.md, seção Tentativas).
EXP_DADOS = $(EXP_BASE)/tentativa-2
EXP_OPCOES = --ordem $(EXP)/ordem-blocos.csv --tarefas $(EXP)/tarefas --agents-md $(EXP)/agents-md

exploratorio: preparar
	$(MAKE) bloco SAIDA=$(EXP_DADOS) BLOCOS=24 OPCOES="$(EXP_OPCOES) $(OPCOES)"; estado=$$?; $(MAKE) medir-exploratorio; exit $$estado

medir-exploratorio:
	$(PY) scripts/medir.py --brutos $(EXP_DADOS) --agente $(AGENTE) --tarefas $(EXP)/tarefas --agents-md $(EXP)/agents-md \
	  --linha-base $(EXP_BASE)/linha-base.csv --brutos-linha-base $(EXP_BASE)/linha-base \
	  --automatico $(EXP_DADOS)/automatico.csv --funcional $(EXP_DADOS)/funcional.csv --regras $(EXP_DADOS)/regras.csv

# A mesma bateria com os outros modelos da família, cada um na sua pasta. A
# tentativa 2 (dados/exploratorio/tentativa-2) é a do Claude Sonnet 5.5.
exploratorio-haiku:
	$(MAKE) exploratorio EXP_DADOS=$(EXP_BASE)/haiku-5-5 OPCOES="--modelo claude-haiku-5-5 $(OPCOES)"

exploratorio-opus:
	$(MAKE) exploratorio EXP_DADOS=$(EXP_BASE)/opus-5-5 OPCOES="--modelo claude-opus-5-5 $(OPCOES)"
