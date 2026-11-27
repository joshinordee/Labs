from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class Customer:
    id: int
    email: str
    name: str


@dataclass(frozen=True)
class MonthlyRevenue:
    month: date  # first day of the month
    order_count: int
    revenue: Decimal


@dataclass(frozen=True)
class TopProduct:
    category: str
    position_in_category: int  # 1 is the best seller
    sku: str
    units_sold: int


@dataclass(frozen=True)
class CustomerSpending:
    customer_id: int
    email: str
    order_count: int
    total_spent: Decimal
    average_order_value: Decimal | None  # None when the customer has no revenue orders
