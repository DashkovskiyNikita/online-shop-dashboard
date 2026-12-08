from datetime import datetime, timedelta
from contextlib import asynccontextmanager
from typing import Optional
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from database import init_db, close_db, get_session
from queries import (
    get_kpi, get_dynamics, get_top_products,
    get_categories, get_statuses, get_geo,
    get_cities_list, get_statuses_list,
    get_cohort_analysis, get_cohort_matrix,
    get_ltv_by_cohort, get_moving_average,
    get_yoy_mom_dod, get_weekdays_analysis,
    get_categories_dynamics, get_customers_by_registration,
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
    date_to = datetime.now()
    date_from = date_to - timedelta(days=days)
    return date_from, date_to


def calc_delta(current: float, previous: float) -> float:
    if previous == 0:
        return 100.0 if current > 0 else 0.0
    return round((current - previous) / previous * 100, 1)


@app.get("/api/kpi")
async def api_kpi(
    period: int = Query(30, ge=1, le=3650),
    status_id: Optional[int] = None,
    city: Optional[str] = None,
):
    date_from, date_to = parse_period(period)
    prev_from = date_from - timedelta(days=period)
    async with get_session() as session:
        kpi = await get_kpi(session, date_from, date_to, status_id, city)
        kpi_prev = await get_kpi(session, prev_from, date_from, status_id, city)
        return {
            "revenue": float(kpi["revenue"]),
            "orders": int(kpi["orders"]),
            "aov": float(kpi["aov"]),
            "customers": int(kpi["customers"]),
            "revenueDelta": calc_delta(float(kpi["revenue"]), float(kpi_prev["revenue"])),
            "ordersDelta": calc_delta(int(kpi["orders"]), int(kpi_prev["orders"])),
            "aovDelta": calc_delta(float(kpi["aov"]), float(kpi_prev["aov"])),
            "customersDelta": calc_delta(int(kpi["customers"]), int(kpi_prev["customers"])),
        }


@app.get("/api/dynamics")
async def api_dynamics(
    period: int = Query(30, ge=1, le=3650),
    group_by: str = Query("day", pattern="^(day|week|month)$"),
    status_id: Optional[int] = None,
    city: Optional[str] = None,
):
    date_from, date_to = parse_period(period)
    async with get_session() as session:
        rows = await get_dynamics(session, date_from, date_to, status_id, city, group_by)
        return {
            "periods": [
                r["period"].strftime("%d.%m.%Y") if hasattr(r["period"], "strftime") else str(r["period"])
                for r in rows
            ],
            "revenue": [float(r["revenue"]) for r in rows],
            "orders": [int(r["orders"]) for r in rows],
        }


@app.get("/api/top-products")
async def api_top_products(
    period: int = Query(30, ge=1, le=3650),
    limit: int = Query(10, ge=1, le=50),
    status_id: Optional[int] = None,
    city: Optional[str] = None,
):
    date_from, date_to = parse_period(period)
    async with get_session() as session:
        rows = await get_top_products(session, date_from, date_to, status_id, city, limit)
        return [{"name": r["name"], "revenue": float(r["revenue"])} for r in rows]


@app.get("/api/categories")
async def api_categories(
    period: int = Query(30, ge=1, le=3650),
    status_id: Optional[int] = None,
    city: Optional[str] = None,
):
    date_from, date_to = parse_period(period)
    async with get_session() as session:
        rows = await get_categories(session, date_from, date_to, status_id, city)
        return [{"name": r["name"], "revenue": float(r["revenue"])} for r in rows]


@app.get("/api/statuses")
async def api_statuses(
    period: int = Query(30, ge=1, le=3650),
    city: Optional[str] = None,
):
    date_from, date_to = parse_period(period)
    async with get_session() as session:
        rows = await get_statuses(session, date_from, date_to, city)
        return [{"name": r["name"], "count": int(r["cnt"])} for r in rows]


@app.get("/api/geo")
async def api_geo(
    period: int = Query(30, ge=1, le=3650),
    limit: int = Query(10, ge=1, le=50),
    status_id: Optional[int] = None,
):
    date_from, date_to = parse_period(period)
    async with get_session() as session:
        rows = await get_geo(session, date_from, date_to, status_id, limit)
        return [{"city": r["city"], "orders": int(r["orders"]), "revenue": float(r["revenue"])} for r in rows]


@app.get("/api/cohort")
async def api_cohort(period: int = Query(365, ge=30, le=3650)):
    date_from, date_to = parse_period(period)
    async with get_session() as session:
        rows = await get_cohort_analysis(session, date_from, date_to)
        return [dict(r) for r in rows]


@app.get("/api/cohort-matrix")
async def api_cohort_matrix(period: int = Query(365, ge=30, le=3650)):
    date_from, date_to = parse_period(period)
    async with get_session() as session:
        rows = await get_cohort_matrix(session, date_from, date_to)
        return [dict(r) for r in rows]


@app.get("/api/ltv")
async def api_ltv(period: int = Query(365, ge=30, le=3650)):
    date_from, date_to = parse_period(period)
    async with get_session() as session:
        rows = await get_ltv_by_cohort(session, date_from, date_to)
        return [dict(r) for r in rows]


@app.get("/api/moving-average")
async def api_moving_average(
    period: int = Query(90, ge=7, le=3650),
    window: int = Query(7, ge=3, le=90),
    status_id: Optional[int] = None,
):
    date_from, date_to = parse_period(period)
    async with get_session() as session:
        rows = await get_moving_average(session, date_from, date_to, window, status_id)
        return {
            "days": [r["day"].strftime("%d.%m.%Y") for r in rows],
            "revenue": [float(r["revenue"]) for r in rows],
            f"ma_{window}": [float(r[f"ma_{window}"]) if r[f"ma_{window}"] is not None else None for r in rows],
        }


@app.get("/api/yoy-mom-dod")
async def api_yoy_mom_dod(
    period: int = Query(365, ge=30, le=3650),
    group_by: str = Query("month", pattern="^(day|week|month)$"),
):
    date_from, date_to = parse_period(period)
    async with get_session() as session:
        rows = await get_yoy_mom_dod(session, date_from, date_to, group_by)
        result = []
        for r in rows:
            period_str = r["period"].strftime("%d.%m.%Y") if hasattr(r["period"], "strftime") else str(r["period"])
            prev_rev = float(r["prev_revenue"]) if r["prev_revenue"] is not None else None
            prev_ord = int(r["prev_orders"]) if r["prev_orders"] is not None else None
            rev = float(r["revenue"])
            orders = int(r["orders"])
            rev_delta = calc_delta(rev, prev_rev) if prev_rev is not None else None
            ord_delta = calc_delta(orders, prev_ord) if prev_ord is not None else None
            result.append({
                "period": period_str,
                "revenue": rev,
                "orders": orders,
                "prev_revenue": prev_rev,
                "prev_orders": prev_ord,
                "revenue_delta": rev_delta,
                "orders_delta": ord_delta,
            })
        return result


@app.get("/api/weekdays")
async def api_weekdays(
    period: int = Query(365, ge=7, le=3650),
    status_id: Optional[int] = None,
):
    date_from, date_to = parse_period(period)
    async with get_session() as session:
        rows = await get_weekdays_analysis(session, date_from, date_to, status_id)
        return [dict(r) for r in rows]


@app.get("/api/categories-dynamics")
async def api_categories_dynamics(
    period: int = Query(365, ge=30, le=3650),
    status_id: Optional[int] = None,
):
    date_from, date_to = parse_period(period)
    async with get_session() as session:
        rows = await get_categories_dynamics(session, date_from, date_to, status_id)
        return [dict(r) for r in rows]


@app.get("/api/customers-registration")
async def api_customers_registration(period: int = Query(365, ge=30, le=3650)):
    date_from, date_to = parse_period(period)
    async with get_session() as session:
        rows = await get_customers_by_registration(session, date_from, date_to)
        return [dict(r) for r in rows]


@app.get("/api/filters")
async def api_filters():
    async with get_session() as session:
        cities = await get_cities_list(session)
        statuses = await get_statuses_list(session)
        return {"cities": cities, "statuses": statuses}


@app.get("/health")
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)