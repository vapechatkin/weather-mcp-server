"""
MCP-сервер с инструментом получения погоды.
Использует бесплатный API wttr.in — ключи не нужны.
"""

import os

import httpx
from mcp.server.fastmcp import FastMCP

PORT = int(os.environ.get("PORT", 8000))
mcp = FastMCP("Weather MCP Server", host="0.0.0.0", port=PORT)


@mcp.tool()
def get_weather(city: str) -> str:
    """
    Возвращает текущую погоду в указанном городе.

    Args:
        city: Название города на английском (например: Moscow, London, Tokyo)
    """
    url = f"https://wttr.in/{city}?format=j1"
    response = httpx.get(url, timeout=10)
    response.raise_for_status()
    data = response.json()

    current = data["current_condition"][0]
    temp_c = current["temp_C"]
    feels_like = current["FeelsLikeC"]
    humidity = current["humidity"]
    wind_kmph = current["windspeedKmph"]
    description = current["weatherDesc"][0]["value"]

    return (
        f"Погода в {city}:\n"
        f"  Состояние: {description}\n"
        f"  Температура: {temp_c}°C (ощущается как {feels_like}°C)\n"
        f"  Влажность: {humidity}%\n"
        f"  Ветер: {wind_kmph} км/ч"
    )


if __name__ == "__main__":
    mcp.run(transport="sse")
