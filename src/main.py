from fastapi import FastAPI
import uvicorn

app = FastAPI()

@app.get("/")
def root():
    return {"success": True}

if __name__ == "__main__":
    uvicorn.run("src.main:app", host="127.0.0.1", port=8081, reload=True)