from __future__ import annotations

import os

from pydantic import BaseModel, Field

from .AbstractBaseResource import AbstractBaseResource
from ..services.MySQLDataService import MySQLDataService


class Order(BaseModel):
    orderNumber: int | None = None
    orderDate: str | None = None
    requiredDate: str | None = None
    shippedDate: str | None = None
    status: str = ""
    comments: str | None = None
    customerNumber: int | None = None


class OrderCollection(BaseModel):
    items: list[Order] = Field(default_factory=list)


def _mysql_config(overrides: dict) -> dict:
    return {
        "host": overrides.get("host", os.getenv("MYSQL_HOST", "localhost")),
        "port": int(overrides.get("port", os.getenv("MYSQL_PORT", 3306))),
        "user": overrides.get("user", os.getenv("MYSQL_USER", "")),
        "password": overrides.get("password", os.getenv("MYSQL_PASSWORD", "")),
        "database": overrides.get("database", os.getenv("MYSQL_DATABASE", "classicmodels")),
        "table": "orders",
        "primary_key_field": "orderNumber",
    }


class OrderResource(AbstractBaseResource):

    def __init__(self, config: dict | None = None) -> None:
        cfg = dict(config or {})
        super().__init__(cfg)
        self._service = MySQLDataService(_mysql_config(cfg))

    def get(self, template: dict) -> OrderCollection:
        rows = self._service.retrieveByTemplate(template)
        return OrderCollection(items=[Order.model_validate(r) for r in rows])

    def get_by_id(self, id: str) -> Order:  # noqa: A002
        row = self._service.retrieveByPrimaryKey(str(id))
        if not row:
            raise ValueError(f"No order with orderNumber {id!r}")
        return Order.model_validate(row)

    def post(self, new_data: Order) -> str:
        data = {k: v for k, v in new_data.model_dump().items() if v is not None}
        return self._service.create(data)

    def delete(self, id: str) -> int:  # noqa: A002
        return self._service.deleteByPrimaryKey(str(id))

    def put(self, character_id: str, new_data: Order) -> int:
        data = new_data.model_dump()
        data["orderNumber"] = int(character_id)
        return self._service.updateByPrimaryKey(character_id, data)
