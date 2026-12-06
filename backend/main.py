from datetime import datetime, timedelta
from contextlib import asynccontextmanager
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from database import init_db, close_db, get_conn
from queries import (
    KPI_QUERY, KPI_PREV_QUERY, DYNAMICS_QUERY,
    TOP_PRODUCTS_QUERY, CATEGORIES_QUERY,
    STATUSES_QUERY, GEO_QUERY,
    CITIES_LIST_QUERY, STATUSES_LIST_QUERY,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield
    await close_db()


app = FastAPI(title="Shop Dashboard API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def parse_period(days: int):
    """Возвращает (date_from, date_to) для периода в днях."""
    date_to = datetime.now()
    date_from = date_to - timedelta(days=days)
    return date_from, date_to


def calc_delta(current: float, previous: float) -> float:
    """Процент изменения между периодами."""
    if previous == 0:
        return 100.0 if current > 0 else 0.0
    return round((current - previous) / previous * 100, 1)


@app.get("/api/dashboard")
async def get_dashboard(
    period: int = Query(30, ge=1, le=365, description="Период в днях"),
    status_id: int | None = Query(None, description="ID статуса заказа"),
    city: str | None = Query(None, description="Город"),
):
    """Главный эндпоинт — возвращает данные для всех виджетов."""
    date_from, date_to = parse_period(period)
    prev_from = date_from - timedelta(days=period)

    async with get_conn() as conn:
        kpi = await conn.fetchrow(KPI_QUERY, date_from, date_to)
        kpi_prev = await conn.fetchrow(KPI_PREV_QUERY, prev_from, date_from)

        kpi_data = {
            "revenue": float(kpi["revenue"]),
            "orders": int(kpi["orders"]),
            "aov": float(kpi["aov"]),
            "customers": int(kpi["customers"]),
            "revenueDelta": calc_delta(float(kpi["revenue"]), float(kpi_prev["revenue"])),
            "ordersDelta": calc_delta(int(kpi["orders"]), int(kpi_prev["orders"])),
            "aovDelta": calc_delta(float(kpi["aov"]), float(kpi_prev["aov"])),
            "customersDelta": calc_delta(int(kpi["customers"]), int(kpi_prev["customers"])),
        }

        dynamics_rows = await conn.fetch(DYNAMICS_QUERY, date_from, date_to)
        dynamics = {
            "days": [r["day"].strftime("%d.%m") for r in dynamics_rows],
            "revenue": [float(r["revenue"]) for r in dynamics_rows],
            "orders": [int(r["orders"]) for r in dynamics_rows],
        }

        top_rows = await conn.fetch(TOP_PRODUCTS_QUERY, date_from, date_to)
        top_products = [{"name": r["name"], "value": float(r["revenue"])} for r in top_rows]

        cat_rows = await conn.fetch(CATEGORIES_QUERY, date_from, date_to)
        categories = [{"name": r["name"], "value": float(r["revenue"])} for r in cat_rows]

        st_rows = await conn.fetch(STATUSES_QUERY, date_from, date_to)
        statuses = [{"name": r["name"], "value": int(r["cnt"])} for r in st_rows]

        geo_rows = await conn.fetch(GEO_QUERY, date_from, date_to)
        geo = [{"city": r["city"], "orders": int(r["orders"])} for r in geo_rows]

    return {
        "kpi": kpi_data,
        "dynamics": dynamics,
        "topProducts": top_products,
        "categories": categories,
        "statuses": statuses,
        "geo": geo,
    }


@app.get("/api/filters")
async def get_filters():
    """Списки для фильтров в UI."""
    async with get_conn() as conn:
        cities = [r["city"] for r in await conn.fetch(CITIES_LIST_QUERY)]
        statuses = [{"id": r["status_id"], "name": r["name"]}
                    for r in await conn.fetch(STATUSES_LIST_QUERY)]
    return {"cities": cities, "statuses": statuses}


@app.get("/health")
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
