from fastapi import FastAPI

app = FastAPI(title="fortress", docs_url=None, redoc_url=None)

ITEMS = [
    {"id": 1, "name": "shield"},
    {"id": 2, "name": "gate"},
    {"id": 3, "name": "tower"},
]


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/items")
def items():
    return ITEMS
