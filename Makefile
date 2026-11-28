COMPOSE := docker compose -f infra/docker-compose.yml
RAG_PORT := 8001
RAG_URL := http://127.0.0.1:$(RAG_PORT)

.PHONY: up down db db-check rag web check seed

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

# RAG API on loopback only. Reads apps/rag/.env (RAG_API_TOKEN, OPENAI_API_KEY, DATABASE_URL).
# --app-dir src is needed because the rag package itself is not installed in the venv.
# experience-service still reaches it via host.docker.internal, which Docker Desktop
# forwards to the host's loopback.
rag:
	cd apps/rag && .venv/bin/uvicorn rag.main:app --app-dir src --host 127.0.0.1 --port $(RAG_PORT)

# Nuxt dev UI on loopback only. Reads apps/web/.env (copy from .env.example).
web:
	cd apps/web && npx nuxt dev --host 127.0.0.1 --port 3000

# Checks auth without calling OpenAI: an empty POST /query never reaches the handler.
# Expect 200, 401, 401, 422. A 422 on "no token" means auth is NOT enforced.
check:
	@tok=$$(grep -E '^RAG_API_TOKEN=' apps/rag/.env | cut -d= -f2-); \
	echo "health       $$(curl -s -o /dev/null -w '%{http_code}' $(RAG_URL)/health)   (want 200)"; \
	echo "no token     $$(curl -s -o /dev/null -w '%{http_code}' -X POST $(RAG_URL)/query)   (want 401)"; \
	echo "wrong token  $$(curl -s -o /dev/null -w '%{http_code}' -X POST -H 'Authorization: Bearer wrong' $(RAG_URL)/query)   (want 401)"; \
	echo "right token  $$(curl -s -o /dev/null -w '%{http_code}' -X POST -H "Authorization: Bearer $$tok" $(RAG_URL)/query)   (want 422)"

# Ingest every PDF in apps/rag/training_data (text chunks + embedded images, captioned by the VLM).
# PDFs already in the documents table are skipped, so this is safe to re-run.
# Runs from apps/rag so thumbnails land in apps/rag/samples/images. Needs `make db` and apps/rag/.env.
seed:
	cd apps/rag && PYTHONPATH=src .venv/bin/python -m rag.ingest_pdf training_data/*.pdf
