
import asyncio
import os

from getpass import getpass

from mcp import ClientSession

from mcp.client.streamable_http import (
    streamable_http_client
)


async def main():

    token = os.getenv("TWIGGY_TEST_TOKEN")

    if not token:
        token = getpass("Enter evaluation JWT: ")

    headers = {
        "Authorization": f"Bearer {token}"
    }

    async with streamable_http_client(
        "http://127.0.0.1:8000/mcp",
        headers=headers
    ) as (read_stream, write_stream, _):

        async with ClientSession(
            read_stream,
            write_stream
        ) as session:

            await session.initialize()

            tools = await session.list_tools()

            print("\nAvailable tools:")

            for tool in tools.tools:
                print(tool.name)

            result = await session.call_tool(
                "search_restaurants",
                arguments={
                    "dish_name": "dosa",
                    "max_price": 400,
                    "limit": 5
                }
            )

            print("\nSearch result:")

            if result.isError:
                print(result.content)

            elif result.structuredContent is not None:
                print(result.structuredContent)

            else:
                print(result.content)


if __name__ == "__main__":
    asyncio.run(main())
