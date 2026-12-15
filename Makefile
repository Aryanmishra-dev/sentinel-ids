.PHONY: setup data train api web test

setup:
	python3 -m venv venv
	./venv/bin/pip install --upgrade pip
	./venv/bin/pip install -r requirements.txt
	cd frontend && npm install

data:
	@if ls data/raw/*.csv >/dev/null 2>&1; then \
		./venv/bin/python -m src.data.prepare; \
	else \
		./venv/bin/python -m src.data.make_synthetic; \
	fi

train:
	./venv/bin/python -m src.models.train

api:
	./venv/bin/uvicorn backend.main:app --reload --port 8000

web:
	cd frontend && npm run dev

test:
	./venv/bin/pytest -v
