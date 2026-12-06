KPI_QUERY = """
SELECT
    COUNT(DISTINCT o.order_id) AS orders,
    COALESCE(SUM(o.total_amount), 0) AS revenue,
    COALESCE(AVG(o.total_amount), 0) AS aov,
    COUNT(DISTINCT o.customer_id) AS customers
FROM "ORDER" o
JOIN order_status s ON s.status_id = o.status_id
WHERE o.order_date >= $1::timestamp
  AND o.order_date <= $2::timestamp
  AND LOWER(s.name) NOT LIKE '%отмен%'
"""

KPI_PREV_QUERY = """
SELECT
    COUNT(DISTINCT o.order_id) AS orders,
    COALESCE(SUM(o.total_amount), 0) AS revenue,
    COALESCE(AVG(o.total_amount), 0) AS aov,
    COUNT(DISTINCT o.customer_id) AS customers
FROM "ORDER" o
JOIN order_status s ON s.status_id = o.status_id
WHERE o.order_date >= $1::timestamp
  AND o.order_date <= $2::timestamp
  AND LOWER(s.name) NOT LIKE '%отмен%'
"""

DYNAMICS_QUERY = """
SELECT
    DATE(o.order_date) AS day,
    COALESCE(SUM(o.total_amount), 0) AS revenue,
    COUNT(*) AS orders
FROM "ORDER" o
WHERE o.order_date >= $1::timestamp
  AND o.order_date <= $2::timestamp
GROUP BY 1
ORDER BY 1
"""

TOP_PRODUCTS_QUERY = """
SELECT
    p.name,
    COALESCE(SUM(oi.quantity * oi.unit_price), 0) AS revenue
FROM order_item oi
JOIN "ORDER" o ON o.order_id = oi.order_id
JOIN product p ON p.product_id = oi.product_id
WHERE o.order_date >= $1::timestamp
  AND o.order_date <= $2::timestamp
GROUP BY p.product_id, p.name
ORDER BY 2 DESC
LIMIT 5
"""

CATEGORIES_QUERY = """
SELECT
    c.name,
    COALESCE(SUM(oi.quantity * oi.unit_price), 0) AS revenue
FROM order_item oi
JOIN "ORDER" o ON o.order_id = oi.order_id
JOIN product p ON p.product_id = oi.product_id
JOIN category c ON c.category_id = p.category_id
WHERE o.order_date >= $1::timestamp
  AND o.order_date <= $2::timestamp
GROUP BY c.category_id, c.name
ORDER BY 2 DESC
"""

STATUSES_QUERY = """
SELECT
    s.name,
    COUNT(*) AS cnt
FROM "ORDER" o
JOIN order_status s ON s.status_id = o.status_id
WHERE o.order_date >= $1::timestamp
  AND o.order_date <= $2::timestamp
GROUP BY s.status_id, s.name
ORDER BY 2 DESC
"""

GEO_QUERY = """
SELECT
    a.city,
    COUNT(*) AS orders,
    COALESCE(SUM(o.total_amount), 0) AS revenue
FROM "ORDER" o
JOIN address a ON a.address_id = o.shipping_address_id
WHERE o.order_date >= $1::timestamp
  AND o.order_date <= $2::timestamp
GROUP BY a.city
ORDER BY 2 DESC
LIMIT 10
"""

CITIES_LIST_QUERY = """
SELECT DISTINCT city
FROM address
WHERE city IS NOT NULL
ORDER BY city
LIMIT 50
"""

STATUSES_LIST_QUERY = """
SELECT status_id, name FROM order_status ORDER BY status_id
"""
