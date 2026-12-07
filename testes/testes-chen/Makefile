# NO SERVIDOR: execute em testes/testes-chen (ou use make -C nessa pasta).
SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c
.ONESHELL:
.DEFAULT_GOAL := help

CHEN_ROOT := $(shell cd ../.. && pwd)
CHEN_RESULTS := $(CURDIR)/results-servidor
CHEN_STATE := $(CURDIR)/.lab
CLAB_VERSION := 0.69.3
NODE ?= target
export CHEN_ROOT CHEN_RESULTS CHEN_STATE CLAB_VERSION NODE
SERVER ?=
SERVER_REPO ?=
export SERVER SERVER_REPO

.PHONY: clean-results get-results help server-check host-check host-setup clab-setup clab-image clab-up clab-status clab-check clab-build clab-shell clab-legitimate host-record clab-down

help:
	@echo 'NO SERVIDOR, nesta pasta:'
	echo '  make host-check       — conferir sistema e recursos'
	echo '  make host-setup       — instalar Docker e Containerlab'
	echo '  make clab-image       — construir imagem'
	echo '  make clab-up          — criar containers e enlace'
	echo '  make clab-status      — consultar containers'
	echo '  make clab-check       — verificar rede e suporte BPF'
	echo '  make clab-build       — compilar eBPF e monitor dentro de target'
	echo '  make clab-shell NODE=target|generator|legitimate — abrir terminal'
	echo '  make clab-legitimate  — cliente TCP legítimo para o iperf no target'
	echo '  make host-record      — salvar informações do ambiente'
	echo '  make clab-down        — remover laboratório, preservando resultados'
	echo '  make clean-results    — apagar resultados do servidor após clab-down (pede confirmação)'
	echo 'NO PC: make get-results SERVER=usuario@servidor SERVER_REPO=/caminho/do/projeto'

server-check:
	@test ! -e /.dockerenv || { echo 'Execute no servidor, fora dos containers.' >&2; exit 1; }
	test -f "$$CHEN_ROOT/lab/Dockerfile"
	test -f "$$CHEN_ROOT/lab/topology.clab.yml"

host-check: server-check
	@cat /etc/os-release
	uname -m
	uname -r
	free -h
	nproc
	df -h "$$CHEN_ROOT"
	for tool in docker containerlab; do
		command -v "$$tool" || echo "$$tool ainda não instalado"
	done

# Mantém instalações existentes. Não instala infraestrutura de virtualização.
host-setup: server-check
	test "$$(uname -m)" = x86_64
	sudo apt-get update
	sudo apt-get install -y ca-certificates curl make git
	if ! command -v docker >/dev/null; then sudo apt-get install -y docker.io; fi
	sudo systemctl enable --now docker
	sudo docker info
	if ! command -v containerlab >/dev/null; then
		mkdir -p "$$CHEN_STATE"
		curl -fL --retry 3 "https://github.com/srl-labs/containerlab/releases/download/v$$CLAB_VERSION/containerlab_$${CLAB_VERSION}_linux_amd64.deb" -o "$$CHEN_STATE/containerlab.deb"
		sudo apt-get install -y "$$CHEN_STATE/containerlab.deb"
	fi
	containerlab version

clab-setup: host-setup

clab-image: server-check
	sudo docker build -t chen-lab:local -f "$$CHEN_ROOT/lab/Dockerfile" "$$CHEN_ROOT"
	sudo docker image inspect chen-lab:local --format '{{.Id}}'

# O marcador é montado pela topologia existente. Não sobrescreve outro ambiente.
clab-up: server-check
	if sudo test -e /etc/xdp-chen-lab; then
		if [ "$$(sudo cat /etc/xdp-chen-lab)" != servidor ]; then
			echo 'Marcador /etc/xdp-chen-lab pertence a outro ambiente; confira antes de continuar.' >&2
			exit 1
		fi
	else
		printf 'servidor\n' | sudo tee /etc/xdp-chen-lab >/dev/null
		sudo chown root:root /etc/xdp-chen-lab
		sudo chmod 644 /etc/xdp-chen-lab
	fi
	test "$$(sudo stat -c %u /etc/xdp-chen-lab)" = 0
	mkdir -p "$$CHEN_ROOT/dataset" "$$CHEN_RESULTS/generator" "$$CHEN_RESULTS/target"
	sudo env CHEN_ROOT="$$CHEN_ROOT" CHEN_RESULTS="$$CHEN_RESULTS" containerlab deploy -t "$$CHEN_ROOT/lab/topology.clab.yml"

clab-status: server-check
	sudo env CHEN_ROOT="$$CHEN_ROOT" CHEN_RESULTS="$$CHEN_RESULTS" containerlab inspect -t "$$CHEN_ROOT/lab/topology.clab.yml"

# Usa os alvos internos dos containers para conferir e compilar o projeto.
clab-check: server-check
	for node in generator target; do
		sudo docker exec "clab-chen-$$node" make -C /workspace/testes/testes-chen/containers check
	done
	sudo docker exec clab-chen-generator ping -c 3 192.168.157.20
	sudo docker exec clab-chen-target findmnt -t bpf /sys/fs/bpf
	sudo docker exec clab-chen-target bpftool feature probe kernel

clab-build: server-check
	sudo docker exec clab-chen-target make -C /workspace/testes/testes-chen/containers build

clab-shell: server-check
	@case "$$NODE" in generator|target|legitimate) ;; *) echo 'Use NODE=generator, NODE=target ou NODE=legitimate.' >&2; exit 1;; esac
	sudo docker exec -it -e 'PROMPT_COMMAND=PS1="\[\e[1;32m\]\u@\h:\w# \[\e[0m\]"' -w /workspace/testes/testes-chen/containers "clab-chen-$$NODE" bash -i

clab-legitimate: server-check
	sudo docker exec clab-chen-legitimate iperf3 -c 192.168.157.20 -B 192.168.157.30 -p 80 -b 1M -t 10 -J

host-record: server-check
	mkdir -p "$$CHEN_RESULTS"
	cat /etc/os-release > "$$CHEN_RESULTS/servidor-os.txt"
	uname -a > "$$CHEN_RESULTS/servidor-kernel.txt"
	git -C "$$CHEN_ROOT" rev-parse HEAD > "$$CHEN_RESULTS/codigo-commit.txt"
	git -C "$$CHEN_ROOT" status --short > "$$CHEN_RESULTS/codigo-status.txt"
	containerlab version > "$$CHEN_RESULTS/containerlab-version.txt"
	sudo docker version > "$$CHEN_RESULTS/docker-version.txt"
	sudo docker image inspect chen-lab:local > "$$CHEN_RESULTS/imagem.json"
	@echo "Registros salvos em $$CHEN_RESULTS"

clab-down: server-check
	sudo env CHEN_ROOT="$$CHEN_ROOT" CHEN_RESULTS="$$CHEN_RESULTS" containerlab destroy -t "$$CHEN_ROOT/lab/topology.clab.yml"
	if [ -d "$$CHEN_RESULTS" ]; then sudo chown -R "$$(id -u):$$(id -g)" "$$CHEN_RESULTS"; fi

# NO PC: baixa os resultados diretamente do servidor.
get-results:
	@test ! -e /etc/xdp-chen-lab
	test ! -e /.dockerenv
	if [ -z "$$SERVER" ] || [[ "$$SERVER" == -* ]] || [[ "$$SERVER" == *[[:space:]]* ]]; then echo 'Informe SERVER=usuario@servidor.' >&2; exit 1; fi
	if [[ "$$SERVER_REPO" != /* ]]; then echo 'Informe SERVER_REPO com o caminho absoluto do projeto no servidor.' >&2; exit 1; fi
	mkdir -p "$$CHEN_RESULTS"
	echo "Copiando resultados de $$SERVER para $$CHEN_RESULTS..."
	rsync -azs --info=progress2 --partial --exclude=.gitkeep "$$SERVER:$$SERVER_REPO/testes/testes-chen/results-servidor/" "$$CHEN_RESULTS/"
	echo 'Transferência concluída com sucesso.'

# NO SERVIDOR: limpeza explícita, independente do download.
clean-results: server-check
	@test "$$(cat /etc/xdp-chen-lab)" = servidor || { echo 'Execute no servidor do laboratório.' >&2; exit 1; }
	[[ "$$CHEN_RESULTS" = "$$PWD/results-servidor" ]] || { echo 'Diretório de resultados inesperado.' >&2; exit 1; }
	test ! -L "$$CHEN_RESULTS" || { echo 'Recusando limpar results-servidor como link simbólico.' >&2; exit 1; }
	if [ ! -d "$$CHEN_RESULTS" ]; then echo 'Não há resultados para limpar.'; exit 0; fi
	running=$$(sudo docker ps --format '{{.Names}}' --filter name=clab-chen-)
	if [ -n "$$running" ]; then echo 'Encerre os testes e execute make clab-down antes da limpeza.' >&2; exit 1; fi
	echo "Serão apagados TODOS os resultados em $$CHEN_RESULTS (incluindo rodadas antigas e registros do ambiente)."
	sudo du -sh -- "$$CHEN_RESULTS"
	read -r -p 'Confira o download. Digite LIMPAR para apagar: ' answer
	if [ "$$answer" != LIMPAR ]; then echo 'Limpeza cancelada.'; exit 0; fi
	sudo find "$$CHEN_RESULTS" -mindepth 1 ! -type d ! -name .gitkeep -delete
	sudo find "$$CHEN_RESULTS" -mindepth 1 -depth -type d -empty -delete
	echo 'Resultados do servidor apagados. A pasta results-servidor e os arquivos .gitkeep foram preservados.'
