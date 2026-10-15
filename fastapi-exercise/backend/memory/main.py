from fastapi import FastAPI
from router import book, user

app = FastAPI()

app.include_router(user.router)
app.include_router(book.router)


@app.get("/health")
async def read_root():
    return {"message": "Hello World"}
