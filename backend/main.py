from fastapi import FastAPI
from pydantic import BaseModel
from model_utils import analyze_query

app = FastAPI()


class QueryInput(BaseModel):
    query: str


@app.post("/analyze")
def analyze(data: QueryInput):
    return analyze_query(data.query)