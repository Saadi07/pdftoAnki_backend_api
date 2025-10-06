from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from config.logger import logger
from database.db import db
from config.configuration import *
from routers.users_router import user_router
from routers.file_router import file_router
from routers.payment_router import payment_router
from routers.deck_router import deck_router
from fastapi.middleware.httpsredirect import HTTPSRedirectMiddleware

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(HTTPSRedirectMiddleware)

@app.get("/" ,tags=["health-check"])
def health_check():
    return {"message": "Server is up and running"}


app.include_router(user_router)
app.include_router(file_router)
app.include_router(payment_router)
app.include_router(deck_router)

# if __name__ == "__main__":
#     uvicorn.run("app:app",host="0.0.0.0",port=8000)
