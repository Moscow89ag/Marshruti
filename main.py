"""Учебное API маршрутов. Запуск в одном процессе, хранение в памяти."""
from itertools import count
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

app = FastAPI(title="Городские маршруты", version="1.0")
static = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=static), name="static")

Stop = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]


class RouteCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(min_length=3, max_length=80)
    city: str = Field(min_length=2, max_length=60)
    budget_min: int = Field(strict=True, ge=10, le=1440)
    stops: list[Stop] = Field(min_length=2, max_length=20)


class Route(RouteCreate):
    id: int
    status: Literal["draft"] = "draft"


routes = [
    Route(id=1, name="Музеи центра", city="Москва", budget_min=120,
          stops=["Кропоткинская", "Музей Пушкина", "Дом Пашкова"]),
    Route(id=2, name="Вдоль Казанки", city="Казань", budget_min=90,
          stops=["Кремль", "Дворец земледельцев", "Набережная"]),
    Route(id=3, name="Вечер на Якиманке", city="Москва", budget_min=75,
          stops=["Октябрьская", "Парк Горького", "Музеон"]),
    Route(id=4, name="Старый Арбат", city="Москва", budget_min=60,
          stops=["Арбатская", "Театр Вахтангова", "Смоленская"]),
    Route(id=5, name="Прогулка у Волги", city="Самара", budget_min=100,
          stops=["Площадь Славы", "Самарская набережная", "Ладья"]),
]
next_id = count(max(route.id for route in routes) + 1)


@app.get("/", include_in_schema=False)
async def index():
    return FileResponse(static / "index.html")


@app.get("/routes", summary="Получить список маршрутов")
async def list_routes(
    city: Annotated[str | None, Query(min_length=2, max_length=60)] = None,
    limit: Annotated[int | None, Query(ge=1)] = None,
) -> list[Route]:
    result = routes
    if city is not None:
        key = city.strip().casefold()
        result = [route for route in routes if route.city.casefold() == key]
    return result[:limit]


@app.get("/routes/{route_id}", summary="Найти маршрут по номеру")
async def get_route(route_id: int) -> Route:
    for route in routes:
        if route.id == route_id:
            return route
    raise HTTPException(status_code=404, detail="Маршрут не найден")


@app.post("/routes", status_code=status.HTTP_201_CREATED, summary="Создать маршрут")
async def create_route(data: RouteCreate) -> Route:
    route = Route(id=next(next_id), **data.model_dump())
    routes.append(route)
    return route
