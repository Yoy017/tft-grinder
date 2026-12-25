.PHONY: dev backend frontend test lint seed

PYTHON := $(shell if [ -x "$(CURDIR)/backend/.venv/bin/python" ]; then echo "$(CURDIR)/backend/.venv/bin/python"; else echo "python3"; fi)

dev:
	@echo "Starting FastAPI backend on :8000 and React UI on :5173..."
	@bash -c 'trap "kill 0" EXIT; \
		(cd backend && $(PYTHON) -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000) & \
		(cd frontend && npm run dev -- --host 0.0.0.0 --port 5173) & \
		wait'

backend:
	cd backend && $(PYTHON) -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

frontend:
	cd frontend && npm run dev -- --host 0.0.0.0 --port 5173

test:
	cd backend && PYTHONPATH=. $(PYTHON) -m pytest -v

lint:
	cd backend && ruff check app tests
	cd frontend && npm run build

seed:
	cd backend && PYTHONPATH=. $(PYTHON) -c "from app.database import init_db; init_db(seed_demo=True); print('Database initialized & seeded.')"
