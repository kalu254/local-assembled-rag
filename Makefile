COMPOSE := docker compose -f infra/docker-compose.yml
RAG_PORT := 8001
RAG_URL := http://127.0.0.1:$(RAG_PORT)
TOOLS_PORT := 8002
ASSIST_PORT := 8003
# The facts service's oracle, in the backend's checkout. Read, never written.
TOOLS_ORACLE ?= $(HOME)/Block-Exit-Projects/mula-backend/specs/assistant-platform/fee-lookups.json

.PHONY: up down db db-check rag web check seed tools check-tools compare-tools assistant check-assistant calibrate scenarios-live conversations-dev

# Everything in infra/ (pgvector + Adminer)
up:
	$(COMPOSE) up -d

down:
	$(COMPOSE) down

# Database only
db:
	$(COMPOSE) up -d db

# Fails unless both vector indexes declared in infra/initdb/01_init.sql exist in the live
# database. See infra/db-check.sh for why the file alone proves nothing.
db-check:
	@sh infra/db-check.sh

# RAG API on loopback only. Reads apps/rag/.env (RAG_API_TOKEN, DATABASE_URL). Needs Ollama
# running with nomic-embed-text and qwen2.5.
# --app-dir src is needed because the rag package itself is not installed in the venv.
# experience-service still reaches it via host.docker.internal, which Docker Desktop
# forwards to the host's loopback.
rag:
	cd apps/rag && .venv/bin/uvicorn rag.main:app --app-dir src --host 127.0.0.1 --port $(RAG_PORT)

# Nuxt dev UI on loopback only. Reads apps/web/.env (copy from .env.example).
web:
	cd apps/web && npx nuxt dev --host 127.0.0.1 --port 3000

# Checks auth without calling any model: an empty POST /query never reaches the handler.
# Expect 200, 401, 401, 422. A 422 on "no token" means auth is NOT enforced.
check:
	@tok=$$(grep -E '^RAG_API_TOKEN=' apps/rag/.env | cut -d= -f2-); \
	echo "health       $$(curl -s -o /dev/null -w '%{http_code}' $(RAG_URL)/health)   (want 200)"; \
	echo "no token     $$(curl -s -o /dev/null -w '%{http_code}' -X POST $(RAG_URL)/query)   (want 401)"; \
	echo "wrong token  $$(curl -s -o /dev/null -w '%{http_code}' -X POST -H 'Authorization: Bearer wrong' $(RAG_URL)/query)   (want 401)"; \
	echo "right token  $$(curl -s -o /dev/null -w '%{http_code}' -X POST -H "Authorization: Bearer $$tok" $(RAG_URL)/query)   (want 422)"

# Ingest every PDF in apps/rag/training_data: text chunks, embedded locally by nomic-embed-text.
# Figures are skipped until a local captioner exists (M6).
# PDFs already in the documents table are skipped, so this is safe to re-run.
# Needs `make db`, Ollama and apps/rag/.env.
seed:
	cd apps/rag && PYTHONPATH=src .venv/bin/python -m rag.ingest_pdf training_data/*.pdf

# The tool door: the MCP server in front of the facts API, on loopback only. Reads apps/tools/.env
# (copy from .env.example) and refuses to start if a required name is unset. Needs auth-service's
# key set to verify a caller, and facts-service to answer a call; it starts without either.
# --no-access-log: the door writes its own lines, and they carry no argument (apps/tools/NOTES.md).
tools:
	cd apps/tools && set -a && . ./.env && set +a && \
	.venv/bin/uvicorn tools_door.main:app --app-dir src --host 127.0.0.1 --port $(TOOLS_PORT) --no-access-log

# Checks the door without calling a tool. Expect 200, 401, 401, 200. A step that cannot run
# says "not run" and why: the last two need tokens from the running auth-service.
check-tools:
	@cd apps/tools && set -a && . ./.env && set +a && \
	TOOLS_URL=http://127.0.0.1:$(TOOLS_PORT) PYTHONPATH=src .venv/bin/python -m tools_door.check

# Every call in the facts service's oracle, through the door with a caller's token and straight
# to the plain API with the door's own, compared value for value and number for number. Needs the
# door (make tools), auth-service and facts-service running. Prints counts and ids, no argument.
compare-tools:
	@cd apps/tools && set -a && . ./.env && set +a && \
	TOOLS_URL=http://127.0.0.1:$(TOOLS_PORT) TOOLS_ORACLE="$(TOOLS_ORACLE)" PYTHONDONTWRITEBYTECODE=1 \
	PYTHONPATH=src .venv/bin/python -m tools_door.compare

# The assistant host: the loop, the hooks and the blocks around the local model, on loopback
# only. Reads apps/assistant/.env (copy from .env.example) and refuses to start if a required
# name is unset. Needs the door (make tools) and Ollama with the model in ASSIST_MODEL.
# --no-access-log: the host writes its own lines, and they carry no question.
assistant:
	cd apps/assistant && set -a && . ./.env && set +a && \
	.venv/bin/uvicorn assistant.main:app --app-dir src --host 127.0.0.1 --port $(ASSIST_PORT) --no-access-log

# Checks the host's auth without asking a question or calling a model. Expect 200, 401, 401, 400.
check-assistant:
	@cd apps/assistant && set -a && . ./.env && set +a && \
	ASSIST_URL=http://127.0.0.1:$(ASSIST_PORT) PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src \
	.venv/bin/python -m assistant.check

# The check on questions that are not held out (FR-R-38). Each runs the host's loop with the real
# model, the real door (make tools) and the real fee service, and none reads a held-out set.
LIVE = cd apps/assistant && set -a && . ./.env && set +a && PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src \
	.venv/bin/python -m assistant.live

# The 118 calibration questions, one turn each. Prints what the customer got and whether the mark
# is met, and records what reached the door and what came back under apps/assistant/eval/results.
calibrate:
	@$(LIVE) calibrate

# Scenarios 7, 10, 11 and 12 in both memory arrangements. Fails when a block or an outcome is not
# what the spec states in the arrangement the host runs in, ASSIST_MEMORY. The other is printed
# and recorded beside it. Writes a record under apps/assistant/eval/results/.
scenarios-live:
	@$(LIVE) scenarios

# The development conversations in both arrangements: for each turn, the services shown beside
# the service it asks about. Decides on the arrangement the host runs in, as scenarios-live does.
conversations-dev:
	@$(LIVE) conversations
