from fastapi import FastAPI
import uvicorn
import os

app = FastAPI(
    title="Mini Bank API",
    description="REST API for basic banking functionality",
    version="1.0.0"
)

@app.get("/")
def root():
    return {"success": True, "message": "Mini Bank API"}

@app.get("/health")
def health():
    return {"status": "healthy"}

if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 8081))
    debug = os.getenv("DEBUG", "False").lower() == "true"
    
    uvicorn.run("main_simple:app", host=host, port=port, reload=debug)