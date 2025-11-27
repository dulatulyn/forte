from fastapi import FastAPI
from contextlib import asynccontextmanager
import uvicorn

from .core.Config import settings
from .db.session import init_db
from .api import auth_router, accounts_router, transactions_router, cards_router
from .api.admin_api import router as admin_router
from .api.support import router as support_router
from .api.fraud_admin import router as fraud_admin_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description="REST API for basic banking functionality",
    version=settings.APP_VERSION,
    lifespan=lifespan
)

app.include_router(auth_router, prefix="/api/auth", tags=["Authentication"])
app.include_router(accounts_router, prefix="/api/accounts", tags=["Accounts"])
app.include_router(transactions_router, prefix="/api/transactions", tags=["Transactions"])
app.include_router(cards_router, prefix="/api/cards", tags=["Credit Cards"])
app.include_router(admin_router, prefix="/api/admin", tags=["Admin"])
app.include_router(fraud_admin_router, prefix="/api/admin/fraud", tags=["Fraud Admin"])
app.include_router(support_router, prefix="/api/support", tags=["Support"])


@app.get("/")
def root():
    return {"success": True, "message": "Mini Bank API"}


if __name__ == "__main__":
    uvicorn.run("src.main:app", host=settings.HOST, port=settings.PORT, reload=settings.DEBUG)