from __future__ import annotations

import json
import os
from decimal import Decimal
import datetime

import pymysql
import pymysql.cursors

from .AbstractBaseDataService import AbstractBaseDataService


class MySQLDataService(AbstractBaseDataService):
    """
    MySQL-backed data service using pymysql.

    Required config keys: table, primary_key_field (str or list[str] for composite PKs).
    Connection settings fall back to environment variables:
      MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE.
    """

    def __init__(self, config: dict) -> None:
        super().__init__(config)
        self._table = config["table"]
        pkf = config.get("primary_key_field", "id")
        self._pk_fields: list[str] = pkf if isinstance(pkf, list) else [pkf]

    def _get_connection(self) -> pymysql.Connection:
        return pymysql.connect(
            host=str(self.config.get("host", os.getenv("MYSQL_HOST", "localhost"))),
            port=int(self.config.get("port", os.getenv("MYSQL_PORT", 3306))),
            user=str(self.config.get("user", os.getenv("MYSQL_USER", ""))),
            password=str(self.config.get("password", os.getenv("MYSQL_PASSWORD", ""))),
            database=str(self.config.get("database", os.getenv("MYSQL_DATABASE", "classicmodels"))),
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=True,
        )

    @staticmethod
    def _serialize_row(row: dict) -> dict:
        result = {}
        for k, v in row.items():
            if isinstance(v, Decimal):
                result[k] = float(v)
            elif isinstance(v, (datetime.date, datetime.datetime)):
                result[k] = v.isoformat()
            else:
                result[k] = v
        return result

    def _parse_pk(self, primary_key: str) -> dict:
        """Return a {column: value} dict for WHERE clauses."""
        if len(self._pk_fields) == 1:
            return {self._pk_fields[0]: primary_key}
        # composite key: primary_key is a JSON-encoded dict
        return json.loads(primary_key)

    def retrieveByPrimaryKey(self, primary_key: str) -> dict:
        pk_dict = self._parse_pk(primary_key)
        where = " AND ".join(f"`{k}` = %s" for k in pk_dict)
        sql = f"SELECT * FROM `{self._table}` WHERE {where}"
        conn = self._get_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute(sql, list(pk_dict.values()))
                row = cursor.fetchone()
        finally:
            conn.close()
        return self._serialize_row(dict(row)) if row else {}

    def retrieveByTemplate(self, template: dict) -> list[dict]:
        if template:
            where = " AND ".join(f"`{k}` = %s" for k in template)
            sql = f"SELECT * FROM `{self._table}` WHERE {where}"
            params: list = list(template.values())
        else:
            sql = f"SELECT * FROM `{self._table}`"
            params = []
        conn = self._get_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute(sql, params)
                rows = cursor.fetchall()
        finally:
            conn.close()
        return [self._serialize_row(dict(r)) for r in rows]

    def create(self, payload: dict) -> str:
        columns = ", ".join(f"`{k}`" for k in payload)
        placeholders = ", ".join("%s" for _ in payload)
        sql = f"INSERT INTO `{self._table}` ({columns}) VALUES ({placeholders})"
        conn = self._get_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute(sql, list(payload.values()))
                last_id = cursor.lastrowid
        finally:
            conn.close()
        if len(self._pk_fields) == 1:
            pk_val = payload.get(self._pk_fields[0], last_id)
            return str(pk_val)
        return json.dumps({k: payload.get(k) for k in self._pk_fields})

    def updateByPrimaryKey(self, primary_key: str, payload: dict) -> int:
        pk_dict = self._parse_pk(primary_key)
        update_data = {k: v for k, v in payload.items() if k not in pk_dict}
        if not update_data:
            return 0
        set_clause = ", ".join(f"`{k}` = %s" for k in update_data)
        where = " AND ".join(f"`{k}` = %s" for k in pk_dict)
        sql = f"UPDATE `{self._table}` SET {set_clause} WHERE {where}"
        conn = self._get_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute(sql, list(update_data.values()) + list(pk_dict.values()))
                return cursor.rowcount
        finally:
            conn.close()

    def deleteByPrimaryKey(self, primary_key: str) -> int:
        pk_dict = self._parse_pk(primary_key)
        where = " AND ".join(f"`{k}` = %s" for k in pk_dict)
        sql = f"DELETE FROM `{self._table}` WHERE {where}"
        conn = self._get_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute(sql, list(pk_dict.values()))
                return cursor.rowcount
        finally:
            conn.close()
