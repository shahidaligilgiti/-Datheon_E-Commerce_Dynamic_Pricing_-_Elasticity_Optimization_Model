"""FastAPI service for SKU pricing recommendations.

Run locally after generating project outputs:
    python run_project.py
    uvicorn api.main:app --reload

Interactive API documentation is available at /docs.
"""
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from api.schemas import HealthResponse, PricingRecommendation, RecommendationList
from src.recommendations import load_recommendations, get_recommendation

app = FastAPI(
    title="Pricing Recommendation API",
    description=(
        "Returns model-based recommended prices, projected demand volume, "
        "and estimated profit metrics for supported SKUs. Results are "
        "demonstration estimates based on the project's input data."
    ),
    version="1.0.0",
)


def _load_frame():
    try:
        return load_recommendations()
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def home():
    return """<!doctype html><html><head><title>Pricing Recommendation API</title>
    <style>body{font-family:Arial;max-width:760px;margin:50px auto;padding:0 20px;line-height:1.6}
    a{color:#0969da}code{background:#f1f3f5;padding:3px 6px;border-radius:4px}</style></head>
    <body><h1>Pricing Recommendation API</h1><p>API service for SKU-level recommended prices,
    projected volume lift, and estimated profit metrics.</p><p><a href='/docs'>Open interactive API tester (Swagger UI)</a></p>
    <p><a href='/health'>Check service health</a></p></body></html>"""


@app.get("/health", response_model=HealthResponse, tags=["Service"])
def health():
    frame = _load_frame()
    return HealthResponse(status="ok", recommendations_loaded=len(frame))


@app.get("/recommendations", response_model=RecommendationList, tags=["Pricing"])
def list_recommendations(
    limit: int = Query(default=50, ge=1, le=500),
    min_profit_change_pct: float | None = Query(default=None),
):
    """List pricing recommendations, optionally filtered by estimated profit change."""
    frame = _load_frame().copy()
    if min_profit_change_pct is not None:
        frame = frame.loc[frame["estimated_profit_change_pct"] >= min_profit_change_pct]
    frame = frame.head(limit)
    records = frame.replace({float("nan"): None}).to_dict(orient="records")
    return RecommendationList(count=len(records), recommendations=records)


@app.get("/recommendations/{sku_id}", response_model=PricingRecommendation, tags=["Pricing"])
def recommendation_for_sku(sku_id: str):
    """Get the recommended price and projected volume lift for one SKU."""
    frame = _load_frame()
    result = get_recommendation(frame, sku_id)
    if result is None:
        raise HTTPException(status_code=404, detail=f"No recommendation found for SKU {sku_id}")
    return result
