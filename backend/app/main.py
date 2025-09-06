import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .api import routes
from docstrange import DocumentExtractor

app = FastAPI(title="Inventory Management API")

app.include_router(routes.router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health_check():
    return {"status": "ok"}
