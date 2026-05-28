from fastapi import FastAPI
from pydantic import BaseModel

try:
    from .model_utils import analyze_query, explore_verses, get_system_stats
except ImportError:
    from model_utils import analyze_query, explore_verses, get_system_stats

app = FastAPI()


class QueryInput(BaseModel):
    query: str


class ExploreInput(BaseModel):
    search: str = ""
    disease: str = ""
    dosha: str = ""
    chapter: str = ""
    limit: int = 80


@app.post("/analyze")
def analyze(data: QueryInput):
    return analyze_query(data.query)


@app.get("/stats")
def stats():
    return get_system_stats()


@app.post("/explore")
def explore(data: ExploreInput):
    return explore_verses(
        search=data.search,
        disease=data.disease,
        dosha=data.dosha,
        chapter=data.chapter,
        limit=data.limit,
    )
