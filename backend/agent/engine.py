
import asyncio
import time
import json
import logging

from google.genai import types

from backend.agent.config import (
    client,
    GEMINI_MODEL,
    gemini_rate_limiter,
    MAX_AGENT_STEPS,
    MAX_TOOL_CALLS
)

from backend.agent.prompts import SYSTEM_PROMPT

from backend.agent.mcp_client import (
    connect_mcp,
    discover_tools,
    execute_tool
)
from backend.agent.retries import call_with_transient_retries

logger = logging.getLogger(__name__)

READ_ONLY_TOOLS = {
    "search_restaurants",
    "get_menu",
    "view_cart",
    "track_order"
}

async def run_agent(
    message: str,
    history: list,
    token: str
):

    start_time = time.perf_counter()

    tool_count = 0
    input_tokens = 0
    output_tokens = 0

    completed = False
    tool_cache = {}

    history.append(
        types.Content(
            role="user",
            parts=[
                types.Part.from_text(
                    text=message
                )
            ]
        )
    )

    async with connect_mcp(token) as session:

        declarations = await discover_tools(session)

        config = types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            tools=[
                types.Tool(
                    function_declarations=declarations
                )
            ],
            automatic_function_calling=(
                types.AutomaticFunctionCallingConfig(
                    disable=True
                )
            ),
            temperature=0.2
        )

        for step in range(MAX_AGENT_STEPS):

            yield {
                "type": "thinking",
                "step": step + 1
            }

            response = await call_with_transient_retries(
                lambda: client.aio.models.generate_content(
                    model=GEMINI_MODEL,
                    contents=history,
                    config=config
                ),
                timeout=45,
                label="Gemini generation",
                before_attempt=gemini_rate_limiter.acquire
            )

            usage = response.usage_metadata

            if usage is not None:

                input_tokens += (
                    usage.prompt_token_count or 0
                )

                output_tokens += (
                    usage.candidates_token_count or 0
                )

            if not response.candidates:

                raise RuntimeError(
                    "Model returned no candidates"
                )

            model_content = response.candidates[0].content

            if model_content is None:

                raise RuntimeError(
                    "Model returned no content"
                )

            history.append(model_content)

            calls = response.function_calls or []

            if not calls:

                yield {
                    "type": "message",
                    "text": response.text or (
                        "I could not generate a response."
                    )
                }

                completed = True

                break

            responses = []

            for call in calls:

                name = call.name
                arguments = dict(call.args or {})

                cache_key = (
                    name,
                    json.dumps(
                        arguments,
                        sort_keys=True,
                        default=str
                    )
                )

                if (
                    name in READ_ONLY_TOOLS
                    and cache_key in tool_cache
                ):

                    result = tool_cache[cache_key]

                elif tool_count >= MAX_TOOL_CALLS:

                    result = {
                        "success": False,
                        "error": "Tool call limit reached"
                    }

                else:

                    tool_count += 1

                    yield {
                        "type": "tool_start",
                        "name": name,
                        "arguments": arguments
                    }

                    tool_start = time.perf_counter()

                    if name not in READ_ONLY_TOOLS:

                        tool_cache.clear()

                    try:

                        if name in READ_ONLY_TOOLS:
                            result = await call_with_transient_retries(
                                lambda: execute_tool(
                                    session,
                                    name,
                                    arguments
                                ),
                                timeout=20,
                                label=f"read-only MCP tool {name}"
                            )
                        else:
                            result = await asyncio.wait_for(
                                execute_tool(
                                    session,
                                    name,
                                    arguments
                                ),
                                timeout=20
                            )

                    except asyncio.TimeoutError:

                        result = {
                            "success": False,
                            "error": (
                                "Tool timed out. "
                                "Operation outcome may be unknown. "
                                "Do not blindly retry a write."
                            )
                        }

                    elapsed = (
                        time.perf_counter() - tool_start
                    ) * 1000

                    if (
                        name in READ_ONLY_TOOLS
                        and result["success"]
                    ):

                        tool_cache[cache_key] = result

                    if not result["success"]:

                        logger.warning(
                            "MCP tool %s returned an error",
                            name
                        )

                    yield {
                        "type": "tool_end",
                        "name": name,
                        "success": result["success"],
                        "duration_ms": round(elapsed, 2)
                    }

                    if (
                        name == "preview_order"
                        and result["success"]
                    ):

                        yield {
                            "type": "checkout_preview",
                            "data": result["data"]
                        }

                function_response = (
                    types.Part.from_function_response(
                        name=name,
                        response=result
                    )
                )

                if getattr(call, "id", None):

                    function_response.function_response.id = call.id

                responses.append(function_response)

            history.append(
                types.Content(
                    role="user",
                    parts=responses
                )
            )

            if tool_count >= MAX_TOOL_CALLS:

                break

        if not completed:

            yield {
                "type": "thinking",
                "step": "final_response"
            }

            final_config = types.GenerateContentConfig(
                system_instruction=(
                    SYSTEM_PROMPT
                    + """

FINAL RESPONSE MODE:

The tool execution phase has ended.

Do not request or execute additional tools.

Answer the user's request using only verified
information already present in the conversation
and tool results.

If suitable dishes were found, recommend them.

If the available results are incomplete,
explain the limitation clearly.

Never invent dishes, prices, IDs or delivery times.

Never claim a cart modification or order placement
succeeded unless the corresponding tool confirmed it.

If approval is still required, ask the user
for confirmation without placing the order.

If an operation's outcome is uncertain,
ask the user to check their cart or order.
"""
                ),
                tools=[
                    types.Tool(
                        function_declarations=declarations
                    )
                ],
                tool_config=types.ToolConfig(
                    function_calling_config=(
                        types.FunctionCallingConfig(
                            mode="NONE"
                        )
                    )
                ),
                automatic_function_calling=(
                    types.AutomaticFunctionCallingConfig(
                        disable=True
                    )
                ),
                temperature=0.2
            )

            final_text = (
                "I could not complete this request with the "
                "available information. Please check your cart "
                "or try a more specific request."
            )

            try:

                final_response = await call_with_transient_retries(
                    lambda: client.aio.models.generate_content(
                        model=GEMINI_MODEL,
                        contents=history,
                        config=final_config
                    ),
                    timeout=45,
                    label="final Gemini generation",
                    before_attempt=gemini_rate_limiter.acquire
                )

                usage = final_response.usage_metadata

                if usage is not None:

                    input_tokens += (
                        usage.prompt_token_count or 0
                    )

                    output_tokens += (
                        usage.candidates_token_count or 0
                    )

                if final_response.text:

                    final_text = final_response.text

            except Exception as error:

                logger.exception(
                    "Final response generation failed"
                )
                yield {
                    "type": "error",
                    "message": "Final response generation failed.",
                    "error_type": type(error).__name__
                }

            history.append(
                types.Content(
                    role="model",
                    parts=[
                        types.Part.from_text(
                            text=final_text
                        )
                    ]
                )
            )

            yield {
                "type": "message",
                "text": final_text
            }

    latency = (
        time.perf_counter() - start_time
    ) * 1000

    yield {
        "type": "metrics",
        "tool_calls": tool_count,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "latency_ms": round(latency, 2)
    }
