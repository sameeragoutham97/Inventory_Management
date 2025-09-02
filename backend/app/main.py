import os
from fastapi import FastAPI
from .api import routes
from docstrange import DocumentExtractor

app = FastAPI(title="Inventory Management API")

app.include_router(routes.router)

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.get("/test-docstrange-patterns")
async def test_docstrange_patterns():
    results = []
    api_key = os.getenv("DOCSTRANGE_API_KEY")
    
    if not api_key:
        return {"error": "API_KEY environment variable not found"}
    
    patterns = [
        {"api_key": api_key},
        {"key": api_key},
        {"token": api_key},
        {"auth_token": api_key}
    ]
    
    for pattern in patterns:
        try:
            extractor = DocumentExtractor(**pattern)
            results.append({"pattern": pattern, "status": "✅ Success"})
            break  # Stop on first success
        except Exception as e:
            results.append({"pattern": list(pattern.keys())[0], "status": f"❌ Failed: {str(e)}"})
    
    return {"results": results}
