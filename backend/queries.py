from datetime import datetime
from typing import Optional
from sqlalchemy import select, func, case, text, Integer
from sqlalchemy.ext.asyncio import AsyncSession
from models import Order, OrderStatus, OrderItem, Product, Category, Customer, Address


async def get_kpi(session: AsyncSession, date_from: datetime, date_to: datetime,
                  status_id: Optional[int] = None, city: Optional[str] = None):
    filters = [
        Order.order_date >= date_from,
        Order.order_date <= date_to,
        func.lower(OrderStatus.name).notlike("%отмен%"),
    ]
    if status_id is not None:
        filters.append(Order.status_id == status_id)

    stmt = (
        select(
            func.count(Order.order_id).label("orders"),
            func.coalesce(func.sum(Order.total_amount), 0).label("revenue"),
            func.coalesce(func.avg(Order.total_amount), 0).label("aov"),
            func.count(func.distinct(Order.customer_id)).label("customers"),
        )
        .select_from(Order)
        .join(OrderStatus, Order.status_id == OrderStatus.status_id)
        .where(*filters)
    )

    if city:
        stmt = stmt.join(Address, Order.shipping_address_id == Address.address_id).where(Address.city == city)

    result = await session.execute(stmt)
    return result.mappings().first()


async def get_dynamics(session: AsyncSession, date_from: datetime, date_to: datetime,
                       status_id: Optional[int] = None, city: Optional[str] = None,
                       group_by: str = "day"):
    if group_by == "week":
        period_expr = func.date_trunc("week", Order.order_date).label("period")
    elif group_by == "month":
        period_expr = func.date_trunc("month", Order.order_date).label("period")
    else:
        period_expr = func.date(Order.order_date).label("period")

    filters = [
        Order.order_date >= date_from,
        Order.order_date <= date_to,
        Order.status_id != 7,
    ]
    if status_id is not None:
        filters.append(Order.status_id == status_id)

    stmt = (
        select(
            period_expr,
            func.coalesce(func.sum(Order.total_amount), 0).label("revenue"),
            func.count(Order.order_id).label("orders"),
        )
        .select_from(Order)
        .where(*filters)
    )

    if city:
        stmt = stmt.join(Address, Order.shipping_address_id == Address.address_id).where(Address.city == city)

    stmt = stmt.group_by("period").order_by("period")

    result = await session.execute(stmt)
    return result.mappings().all()


async def get_top_products(session: AsyncSession, date_from: datetime, date_to: datetime,
                           status_id: Optional[int] = None, city: Optional[str] = None,
                           limit: int = 5):
    filters = [
        Order.order_date >= date_from,
        Order.order_date <= date_to,
        Order.status_id != 7,
    ]
    if status_id is not None:
        filters.append(Order.status_id == status_id)

    revenue_expr = func.coalesce(func.sum(OrderItem.quantity * OrderItem.unit_price), 0).label("revenue")

    stmt = (
        select(Product.name, revenue_expr)
        .select_from(Order)
        .join(OrderItem, Order.order_id == OrderItem.order_id)
        .join(Product, OrderItem.product_id == Product.product_id)
        .where(*filters)
        .group_by(Product.product_id, Product.name)
        .order_by(revenue_expr.desc())
        .limit(limit)
    )

    if city:
        stmt = stmt.join(Address, Order.shipping_address_id == Address.address_id).where(Address.city == city)

    result = await session.execute(stmt)
    return result.mappings().all()


async def get_categories(session: AsyncSession, date_from: datetime, date_to: datetime,
                         status_id: Optional[int] = None, city: Optional[str] = None):
    filters = [
        Order.order_date >= date_from,
        Order.order_date <= date_to,
        Order.status_id != 7,
    ]
    if status_id is not None:
        filters.append(Order.status_id == status_id)

    revenue_expr = func.coalesce(func.sum(OrderItem.quantity * OrderItem.unit_price), 0).label("revenue")

    stmt = (
        select(Category.name, revenue_expr)
        .select_from(Order)
        .join(OrderItem, Order.order_id == OrderItem.order_id)
        .join(Product, OrderItem.product_id == Product.product_id)
        .join(Category, Product.category_id == Category.category_id)
        .where(*filters)
        .group_by(Category.category_id, Category.name)
        .order_by(revenue_expr.desc())
    )

    if city:
        stmt = stmt.join(Address, Order.shipping_address_id == Address.address_id).where(Address.city == city)

    result = await session.execute(stmt)
    return result.mappings().all()


async def get_statuses(session: AsyncSession, date_from: datetime, date_to: datetime,
                       city: Optional[str] = None):
    stmt = (
        select(OrderStatus.name, func.count(Order.order_id).label("cnt"))
        .select_from(Order)
        .join(OrderStatus, Order.status_id == OrderStatus.status_id)
        .where(Order.order_date >= date_from, Order.order_date <= date_to)
        .group_by(OrderStatus.status_id, OrderStatus.name)
        .order_by(func.count(Order.order_id).desc())
    )

    if city:
        stmt = stmt.join(Address, Order.shipping_address_id == Address.address_id).where(Address.city == city)

    result = await session.execute(stmt)
    return result.mappings().all()


async def get_geo(session: AsyncSession, date_from: datetime, date_to: datetime,
                  status_id: Optional[int] = None, limit: int = 10):
    filters = [
        Order.order_date >= date_from,
        Order.order_date <= date_to,
        Order.status_id != 7,
    ]
    if status_id is not None:
        filters.append(Order.status_id == status_id)

    stmt = (
        select(
            Address.city,
            func.count(Order.order_id).label("orders"),
            func.coalesce(func.sum(Order.total_amount), 0).label("revenue"),
        )
        .select_from(Order)
        .join(Address, Order.shipping_address_id == Address.address_id)
        .where(*filters)
        .group_by(Address.city)
        .order_by(func.count(Order.order_id).desc())
        .limit(limit)
    )

    result = await session.execute(stmt)
    return result.mappings().all()


async def get_cities_list(session: AsyncSession):
    stmt = select(Address.city).where(Address.city.isnot(None)).distinct().order_by(Address.city).limit(50)
    result = await session.execute(stmt)
    return [r[0] for r in result.all()]


async def get_statuses_list(session: AsyncSession):
    stmt = select(OrderStatus.status_id, OrderStatus.name).order_by(OrderStatus.status_id)
    result = await session.execute(stmt)
    return [{"id": r[0], "name": r[1]} for r in result.all()]


async def get_cohort_analysis(session: AsyncSession, date_from: datetime, date_to: datetime):
    sql = text("""
    WITH customer_cohort AS (
        SELECT customer_id, DATE_TRUNC('month', MIN(order_date))::DATE AS cohort_month
        FROM "ORDER" WHERE status_id != 7 AND order_date >= :date_from AND order_date <= :date_to
        GROUP BY customer_id
    ),
    cohort_activity AS (
        SELECT cc.cohort_month,
               EXTRACT(YEAR FROM AGE(DATE_TRUNC('month', o.order_date), cc.cohort_month)) * 12 
               + EXTRACT(MONTH FROM AGE(DATE_TRUNC('month', o.order_date), cc.cohort_month))::INT AS months_since_first,
               COUNT(DISTINCT o.customer_id) AS active_customers
        FROM "ORDER" o JOIN customer_cohort cc ON o.customer_id = cc.customer_id
        WHERE o.status_id != 7
        GROUP BY cc.cohort_month, months_since_first
    ),
    cohort_size AS (
        SELECT cohort_month, COUNT(DISTINCT customer_id) AS cohort_size FROM customer_cohort GROUP BY cohort_month
    )
    SELECT TO_CHAR(ca.cohort_month, 'YYYY-MM') AS cohort, cs.cohort_size, ca.months_since_first AS month_number,
           ca.active_customers, ROUND(ca.active_customers * 100.0 / cs.cohort_size, 2) AS retention_rate
    FROM cohort_activity ca JOIN cohort_size cs ON ca.cohort_month = cs.cohort_month
    ORDER BY ca.cohort_month, ca.months_since_first
    """)
    result = await session.execute(sql, {"date_from": date_from, "date_to": date_to})
    return result.mappings().all()


async def get_cohort_matrix(session: AsyncSession, date_from: datetime, date_to: datetime):
    sql = text("""
    WITH customer_cohort AS (
        SELECT customer_id, DATE_TRUNC('month', MIN(order_date))::DATE AS cohort_month
        FROM "ORDER" WHERE status_id != 7 AND order_date >= :date_from AND order_date <= :date_to
        GROUP BY customer_id
    ),
    cohort_activity AS (
        SELECT cc.cohort_month,
               EXTRACT(YEAR FROM AGE(DATE_TRUNC('month', o.order_date), cc.cohort_month)) * 12 
               + EXTRACT(MONTH FROM AGE(DATE_TRUNC('month', o.order_date), cc.cohort_month))::INT AS months_since_first,
               COUNT(DISTINCT o.customer_id) AS active_customers
        FROM "ORDER" o JOIN customer_cohort cc ON o.customer_id = cc.customer_id
        WHERE o.status_id != 7
        GROUP BY cc.cohort_month, months_since_first
    ),
    cohort_size AS (
        SELECT cohort_month, COUNT(DISTINCT customer_id) AS cohort_size FROM customer_cohort GROUP BY cohort_month
    )
    SELECT TO_CHAR(ca.cohort_month, 'YYYY-MM') AS cohort, cs.cohort_size AS total_customers,
           ROUND(MAX(CASE WHEN ca.months_since_first = 0 THEN ca.active_customers END) * 100.0 / cs.cohort_size, 2) AS month_0,
           ROUND(MAX(CASE WHEN ca.months_since_first = 1 THEN ca.active_customers END) * 100.0 / cs.cohort_size, 2) AS month_1,
           ROUND(MAX(CASE WHEN ca.months_since_first = 2 THEN ca.active_customers END) * 100.0 / cs.cohort_size, 2) AS month_2,
           ROUND(MAX(CASE WHEN ca.months_since_first = 3 THEN ca.active_customers END) * 100.0 / cs.cohort_size, 2) AS month_3,
           ROUND(MAX(CASE WHEN ca.months_since_first = 4 THEN ca.active_customers END) * 100.0 / cs.cohort_size, 2) AS month_4,
           ROUND(MAX(CASE WHEN ca.months_since_first = 5 THEN ca.active_customers END) * 100.0 / cs.cohort_size, 2) AS month_5
    FROM cohort_activity ca JOIN cohort_size cs ON ca.cohort_month = cs.cohort_month
    GROUP BY ca.cohort_month, cs.cohort_size ORDER BY ca.cohort_month
    """)
    result = await session.execute(sql, {"date_from": date_from, "date_to": date_to})
    return result.mappings().all()


async def get_ltv_by_cohort(session: AsyncSession, date_from: datetime, date_to: datetime):
    sql = text("""
    WITH customer_cohort AS (
        SELECT customer_id, DATE_TRUNC('month', MIN(order_date))::DATE AS cohort_month
        FROM "ORDER" WHERE status_id != 7 AND order_date >= :date_from AND order_date <= :date_to
        GROUP BY customer_id
    ),
    cohort_revenue AS (
        SELECT cc.cohort_month,
               EXTRACT(YEAR FROM AGE(DATE_TRUNC('month', o.order_date), cc.cohort_month)) * 12 
               + EXTRACT(MONTH FROM AGE(DATE_TRUNC('month', o.order_date), cc.cohort_month))::INT AS months_since_first,
               SUM(o.total_amount) AS revenue
        FROM "ORDER" o JOIN customer_cohort cc ON o.customer_id = cc.customer_id
        WHERE o.status_id != 7
        GROUP BY cc.cohort_month, months_since_first
    ),
    cohort_size AS (
        SELECT cohort_month, COUNT(DISTINCT customer_id) AS cohort_size FROM customer_cohort GROUP BY cohort_month
    )
    SELECT cr.months_since_first AS month_number, TO_CHAR(cr.cohort_month, 'YYYY-MM') AS cohort,
           ROUND(SUM(cr.revenue) OVER (PARTITION BY cr.cohort_month ORDER BY cr.months_since_first) / NULLIF(cs.cohort_size, 0), 2) AS cumulative_ltv
    FROM cohort_revenue cr JOIN cohort_size cs ON cr.cohort_month = cs.cohort_month
    ORDER BY cr.months_since_first, cr.cohort_month
    """)
    result = await session.execute(sql, {"date_from": date_from, "date_to": date_to})
    return result.mappings().all()


async def get_moving_average(session: AsyncSession, date_from: datetime, date_to: datetime,
                             window: int = 7, status_id: Optional[int] = None):
    filters = [Order.order_date >= date_from, Order.order_date <= date_to, Order.status_id != 7]
    if status_id is not None:
        filters.append(Order.status_id == status_id)

    day_expr = func.date(Order.order_date).label("day")
    daily = (
        select(day_expr, func.sum(Order.total_amount).label("revenue"))
        .select_from(Order)
        .where(*filters)
        .group_by(day_expr)
        .subquery()
    )

    window_expr = window - 1
    ma_col = func.round(
        func.avg(daily.c.revenue).over(order_by=daily.c.day, rows=(-window_expr, 0)), 2
    ).label(f"ma_{window}")

    stmt = select(daily.c.day, daily.c.revenue, ma_col).order_by(daily.c.day)
    result = await session.execute(stmt)
    return result.mappings().all()


async def get_yoy_mom_dod(session: AsyncSession, date_from: datetime, date_to: datetime, group_by: str = "month"):
    if group_by == "week":
        period_expr = func.date_trunc("week", Order.order_date).label("period")
    elif group_by == "month":
        period_expr = func.date_trunc("month", Order.order_date).label("period")
    else:
        period_expr = func.date(Order.order_date).label("period")

    revenue_sum = func.sum(Order.total_amount)
    orders_cnt = func.count(Order.order_id)

    stmt = (
        select(
            period_expr,
            revenue_sum.label("revenue"),
            orders_cnt.label("orders"),
            func.lag(revenue_sum, 1).over(order_by=period_expr).label("prev_revenue"),
            func.lag(orders_cnt, 1).over(order_by=period_expr).label("prev_orders"),
        )
        .select_from(Order)
        .where(Order.order_date >= date_from, Order.order_date <= date_to, Order.status_id != 7)
        .group_by("period")
        .order_by("period")
    )

    result = await session.execute(stmt)
    return result.mappings().all()


async def get_weekdays_analysis(session: AsyncSession, date_from: datetime, date_to: datetime, status_id: Optional[int] = None):
    filters = [
        Order.order_date >= date_from,
        Order.order_date <= date_to,
        Order.status_id != 7,
    ]
    if status_id is not None:
        filters.append(Order.status_id == status_id)

    # Извлекаем день недели (1=Пн, 7=Вс) и явно называем колонку day_of_week
    dow_expr = func.extract("isodow", Order.order_date).cast(Integer).label("day_of_week")

    stmt = (
        select(
            dow_expr,
            func.round(func.avg(Order.total_amount), 2).label("avg_revenue"),
            func.sum(Order.total_amount).label("total_revenue"),
            func.count(Order.order_id).label("total_orders"),
            func.count(func.distinct(func.date(Order.order_date))).label("days_count"),
        )
        .select_from(Order)
        .where(*filters)
        .group_by(dow_expr)
        .order_by(dow_expr)
    )

    result = await session.execute(stmt)
    return result.mappings().all()


async def get_categories_dynamics(session: AsyncSession, date_from: datetime, date_to: datetime, status_id: Optional[int] = None):
    filters = [Order.order_date >= date_from, Order.order_date <= date_to, Order.status_id != 7]
    if status_id is not None:
        filters.append(Order.status_id == status_id)

    month_expr = func.date_trunc("month", Order.order_date).label("month")

    stmt = (
        select(
            month_expr,
            Category.name.label("category"),
            func.sum(OrderItem.quantity * OrderItem.unit_price - OrderItem.discount).label("revenue"),
        )
        .select_from(Order)
        .join(OrderItem, Order.order_id == OrderItem.order_id)
        .join(Product, OrderItem.product_id == Product.product_id)
        .join(Category, Product.category_id == Category.category_id)
        .where(*filters)
        .group_by("month", Category.category_id, Category.name)
        .order_by("month", Category.name)
    )

    result = await session.execute(stmt)
    return result.mappings().all()


async def get_customers_by_registration(session: AsyncSession, date_from: datetime, date_to: datetime):
    month_expr = func.date_trunc("month", Customer.registration_date).label("month")
    stmt = (
        select(
            month_expr,
            func.count(Customer.customer_id).label("new_customers"),
        )
        .select_from(Customer)
        .where(
            Customer.registration_date >= date_from.date(),
            Customer.registration_date <= date_to.date(),
        )
        .group_by("month")
        .order_by("month")
    )

    result = await session.execute(stmt)
    return result.mappings().all()