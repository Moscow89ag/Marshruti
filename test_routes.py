"""Изолированные проверки ASGI-приложения через HTTPX."""
import unittest
from itertools import count
from unittest.mock import patch

import httpx
import main

sample = {"name": "У пруда", "city": "Москва", "budget_min": 45,
          "stops": ["Маяковская", "Патриаршие пруды"]}


class RoutesTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.enterContext(patch.object(main, "routes", main.routes.copy()))
        self.enterContext(patch.object(main, "next_id", count(6)))
        self.client = await self.enterAsyncContext(httpx.AsyncClient(
            transport=httpx.ASGITransport(app=main.app), base_url="http://test"))

    async def ids(self, **params):
        response = await self.client.get("/routes", params=params)
        self.assertEqual(response.status_code, 200)
        return [row["id"] for row in response.json()]

    async def test_all(self):
        self.assertEqual(await self.ids(), [1, 2, 3, 4, 5])

    async def test_city(self):
        self.assertEqual(await self.ids(city="мОскВа"), [1, 3, 4])
        self.assertEqual(await self.ids(city="Омск"), [])

    async def test_limit(self):
        self.assertEqual(await self.ids(limit=2), [1, 2])

    async def test_order(self):
        self.assertEqual(await self.ids(city="Москва", limit=2), [1, 3])

    async def test_by_id(self):
        response = await self.client.get("/routes/1")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["name"], "Музеи центра")

    async def test_missing(self):
        response = await self.client.get("/routes/999")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"], "Маршрут не найден")

    async def test_create(self):
        for number in (6, 7):
            response = await self.client.post("/routes", json=sample)
            self.assertEqual(response.status_code, 201)
            expected = dict(sample, id=number, status="draft")
            self.assertEqual(response.json(), expected)
            self.assertIn(expected, (await self.client.get("/routes")).json())

    async def test_invalid_body(self):
        for change in ({"name": " A "}, {"name": "Я"*81}, {"city": "М"},
                       {"city": "Ю"*61}, {"budget_min": 0}, {"budget_min": "45"},
                       {"stops": ["Парк"]}, {"stops": ["Парк", "  "]},
                       {"id": 99}, {"status": "ready"}):
            with self.subTest(change=change):
                result = await self.client.post("/routes", json=sample | change)
                self.assertEqual(result.status_code, 422)
        self.assertEqual(await self.ids(), [1, 2, 3, 4, 5])

    async def test_invalid_query(self):
        for path in ("/routes?limit=0", "/routes/abc"):
            self.assertEqual((await self.client.get(path)).status_code, 422)
