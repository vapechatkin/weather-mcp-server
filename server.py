import os

import httpx
import mcp.types as types
import uvicorn
from mcp.server import Server
from mcp.server.sse import SseServerTransport
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.routing import Mount, Route

PORT = int(os.environ.get("PORT", 8000))

# 1. Создаём низкоуровневый сервер
server = Server("Weather Server")


# 2. Вручную описываем список инструментов
@server.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="get_weather",
            description="Возвращает текущую погоду в указанном городе.",
            inputSchema={
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "Название города на английском (например: Moscow, London, Tokyo)"
                    }
                },
                "required": ["city"]
            }
        )
    ]


# 3. Вручную обрабатываем вызов инструмента
@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    if name != "get_weather":
        raise ValueError(f"Неизвестный инструмент: {name}")

    city = arguments["city"]
    async with httpx.AsyncClient() as client:
        response = await client.get(f"https://wttr.in/{city}?format=j1", timeout=10)
        response.raise_for_status()

    data = response.json()
    current = data["current_condition"][0]

    result = (
        f"Погода в {city}:\n"
        f"  Состояние: {current['weatherDesc'][0]['value']}\n"
        f"  Температура: {current['temp_C']}°C (ощущается как {current['FeelsLikeC']}°C)\n"
        f"  Влажность: {current['humidity']}%\n"
        f"  Ветер: {current['windspeedKmph']} км/ч"
    )
    return [types.TextContent(type="text", text=result)]


# 4. Вручную настраиваем SSE-транспорт и роутинг
sse_transport = SseServerTransport("/messages/")


async def handle_sse(request: Request):
    async with sse_transport.connect_sse(
        request.scope, request.receive, request._send
    ) as streams:
        await server.run(
            streams[0],
            streams[1],
            server.create_initialization_options()
        )


app = Starlette(routes=[
    Route("/sse", endpoint=handle_sse),
    Mount("/messages/", app=sse_transport.handle_post_message),
])


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=PORT)
