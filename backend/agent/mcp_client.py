
from contextlib import asynccontextmanager

import httpx

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from google.genai import types

from backend.agent.config import MCP_SERVER_URL


ALLOWED_TOOLS = {
    "search_restaurants",
    "get_menu",
    "add_to_cart",
    "view_cart",
    "preview_order",
    "place_order",
    "track_order",
    "cancel_order"
}


@asynccontextmanager
async def connect_mcp(token: str):

    headers = {
        "Authorization": f"Bearer {token}"
    }

    async with httpx.AsyncClient(
        headers=headers,
        timeout=httpx.Timeout(60.0, read=300.0)
    ) as http_client:

        async with streamable_http_client(
            MCP_SERVER_URL,
            http_client=http_client
        ) as (read_stream, write_stream, _):

            async with ClientSession(
                read_stream,
                write_stream
            ) as session:

                await session.initialize()

                yield session


async def discover_tools(session):

    result = await session.list_tools()

    declarations = []

    for tool in result.tools:

        if tool.name not in ALLOWED_TOOLS:
            continue

        declarations.append(
            types.FunctionDeclaration(
                name=tool.name,
                description=tool.description or "",
                parameters_json_schema=tool.inputSchema
            )
        )

    return declarations


async def execute_tool(session, name, arguments):

    if name not in ALLOWED_TOOLS:
        return {
            "success": False,
            "error": "Tool is not allowed"
        }

    result = await session.call_tool(
        name,
        arguments=arguments
    )

    if result.isError:

        return {
            "success": False,
            "error": [
                item.model_dump(mode="json")
                for item in result.content
            ]
        }

    if result.structuredContent is not None:

        return {
            "success": True,
            "data": result.structuredContent
        }

    return {
        "success": True,
        "data": [
            item.model_dump(mode="json")
            for item in result.content
        ]
    }
