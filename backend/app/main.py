from fastapi import FastAPI
from .api import routes

app = FastAPI(title="Inventory Management API")

app.include_router(routes.router)

@app.get("/health")
def health_check():
    return {"status": "ok"}
