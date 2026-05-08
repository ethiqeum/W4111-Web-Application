from __future__ import annotations

import json
import os

from pydantic import BaseModel, Field

from .AbstractBaseResource import AbstractBaseResource
from ..services.MySQLDataService import MySQLDataService


class OrderDetail(BaseModel):
    orderNumber: int | None = None
    productCode: str | None = None
    quantityOrdered: int | None = None
    priceEach: float | None = None
    orderLineNumber: int | None = None


class OrderDetailCollection(BaseModel):
    items: list[OrderDetail] = Field(default_factory=list)


def _mysql_config(overrides: dict) -> dict:
    return {
        "host": overrides.get("host", os.getenv("MYSQL_HOST", "localhost")),
        "port": int(overrides.get("port", os.getenv("MYSQL_PORT", 3306))),
        "user": overrides.get("user", os.getenv("MYSQL_USER", "")),
        "password": overrides.get("password", os.getenv("MYSQL_PASSWORD", "")),
        "database": overrides.get("database", os.getenv("MYSQL_DATABASE", "classicmodels")),
        "table": "orderdetails",
        "primary_key_field": ["orderNumber", "productCode"],
    }


def _composite_key(order_number: str | int, product_code: str) -> str:
    """Encode the composite PK as a JSON string for MySQLDataService."""
    return json.dumps({"orderNumber": str(order_number), "productCode": product_code})


class OrderDetailsResource(AbstractBaseResource):

    def __init__(self, config: dict | None = None) -> None:
        cfg = dict(config or {})
        super().__init__(cfg)
        self._service = MySQLDataService(_mysql_config(cfg))

    def get(self, template: dict) -> OrderDetailCollection:
        rows = self._service.retrieveByTemplate(template)
        return OrderDetailCollection(items=[OrderDetail.model_validate(r) for r in rows])

    def get_by_id(self, id: str) -> OrderDetail:  # noqa: A002
        row = self._service.retrieveByPrimaryKey(id)
        if not row:
            raise ValueError(f"No order detail with composite key {id!r}")
        return OrderDetail.model_validate(row)

    def get_by_composite(self, order_number: str | int, product_code: str) -> OrderDetail:
        return self.get_by_id(_composite_key(order_number, product_code))

    def post(self, new_data: OrderDetail) -> str:
        data = {k: v for k, v in new_data.model_dump().items() if v is not None}
        return self._service.create(data)

    def delete(self, id: str) -> int:  # noqa: A002
        return self._service.deleteByPrimaryKey(id)

    def delete_by_composite(self, order_number: str | int, product_code: str) -> int:
        return self.delete(_composite_key(order_number, product_code))

    def put(self, character_id: str, new_data: OrderDetail) -> int:
        return self._service.updateByPrimaryKey(character_id, new_data.model_dump())

    def put_by_composite(
        self, order_number: str | int, product_code: str, new_data: OrderDetail
    ) -> int:
        return self.put(_composite_key(order_number, product_code), new_data)
