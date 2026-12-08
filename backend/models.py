from sqlalchemy import (
    Column, Integer, String, Text, Numeric, Boolean, Date, DateTime,
    ForeignKey
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class OrderStatus(Base):
    __tablename__ = "order_status"
    status_id = Column(Integer, primary_key=True)
    name = Column(String(50), nullable=False, unique=True)
    description = Column(String(255))


class DeliveryMethod(Base):
    __tablename__ = "delivery_method"
    delivery_method_id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False, unique=True)
    description = Column(Text)
    base_price = Column(Numeric(10, 2), default=0)


class PaymentMethod(Base):
    __tablename__ = "payment_method"
    payment_method_id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False, unique=True)
    description = Column(Text)


class Role(Base):
    __tablename__ = "role"
    role_id = Column(Integer, primary_key=True)
    name = Column(String(50), nullable=False, unique=True)
    description = Column(String(255))


class Warehouse(Base):
    __tablename__ = "warehouse"
    warehouse_id = Column(Integer, primary_key=True)
    name = Column(String(150), nullable=False, unique=True)
    address = Column(String(300), nullable=False)
    city = Column(String(100), nullable=False)


class Supplier(Base):
    __tablename__ = "supplier"
    supplier_id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)
    contact_person = Column(String(150))
    phone = Column(String(20))
    email = Column(String(255))
    country = Column(String(100))


class Customer(Base):
    __tablename__ = "customer"
    customer_id = Column(Integer, primary_key=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(255), nullable=False, unique=True)
    phone = Column(String(20))
    registration_date = Column(Date, nullable=False)
    loyalty_points = Column(Integer, default=0)
    addresses = relationship("Address", back_populates="customer")
    orders = relationship("Order", back_populates="customer")
    reviews = relationship("Review", back_populates="customer")


class Address(Base):
    __tablename__ = "address"
    address_id = Column(Integer, primary_key=True)
    customer_id = Column(Integer, ForeignKey("customer.customer_id", ondelete="CASCADE"), nullable=False)
    address_type = Column(String(20), nullable=False)
    country = Column(String(100), nullable=False)
    city = Column(String(100), nullable=False)
    street = Column(String(200), nullable=False)
    house = Column(String(20), nullable=False)
    apartment = Column(String(20))
    postal_code = Column(String(20))
    customer = relationship("Customer", back_populates="addresses")


class Category(Base):
    __tablename__ = "category"
    category_id = Column(Integer, primary_key=True)
    parent_category_id = Column(Integer, ForeignKey("category.category_id", ondelete="SET NULL"))
    name = Column(String(150), nullable=False, unique=True)
    description = Column(Text)
    products = relationship("Product", back_populates="category")


class Product(Base):
    __tablename__ = "product"
    product_id = Column(Integer, primary_key=True)
    category_id = Column(Integer, ForeignKey("category.category_id", ondelete="RESTRICT"), nullable=False)
    supplier_id = Column(Integer, ForeignKey("supplier.supplier_id", ondelete="RESTRICT"), nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    price = Column(Numeric(12, 2), nullable=False)
    sku = Column(String(50), nullable=False, unique=True)
    is_active = Column(Boolean, nullable=False, default=True)
    category = relationship("Category", back_populates="products")
    supplier = relationship("Supplier")
    order_items = relationship("OrderItem", back_populates="product")


class Order(Base):
    __tablename__ = "ORDER"
    order_id = Column(Integer, primary_key=True)
    customer_id = Column(Integer, ForeignKey("customer.customer_id", ondelete="RESTRICT"), nullable=False)
    order_date = Column(DateTime, nullable=False)
    delivery_method_id = Column(Integer, ForeignKey("delivery_method.delivery_method_id"), nullable=False)
    shipping_address_id = Column(Integer, ForeignKey("address.address_id"), nullable=False)
    billing_address_id = Column(Integer, ForeignKey("address.address_id"), nullable=False)
    status_id = Column(Integer, ForeignKey("order_status.status_id"), nullable=False)
    total_amount = Column(Numeric(12, 2), nullable=False, default=0)
    notes = Column(Text)
    customer = relationship("Customer", back_populates="orders")
    status = relationship("OrderStatus")
    shipping_address = relationship("Address", foreign_keys=[shipping_address_id])
    items = relationship("OrderItem", back_populates="order")


class OrderItem(Base):
    __tablename__ = "order_item"
    order_item_id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey("ORDER.order_id", ondelete="CASCADE"), nullable=False)
    product_id = Column(Integer, ForeignKey("product.product_id", ondelete="RESTRICT"), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Numeric(12, 2), nullable=False)
    discount = Column(Numeric(10, 2), nullable=False, default=0)
    order = relationship("Order", back_populates="items")
    product = relationship("Product", back_populates="order_items")


class Review(Base):
    __tablename__ = "review"
    review_id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey("product.product_id", ondelete="CASCADE"), nullable=False)
    customer_id = Column(Integer, ForeignKey("customer.customer_id", ondelete="CASCADE"), nullable=False)
    rating = Column(Integer, nullable=False)
    comment = Column(Text)
    review_date = Column(Date, nullable=False)
    product = relationship("Product")
    customer = relationship("Customer", back_populates="reviews")