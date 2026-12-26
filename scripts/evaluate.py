import argparse
import asyncio
import json
import logging
import math
import os
import re
import shutil
import tempfile
import time
import traceback

from datetime import datetime, timezone
from pathlib import Path

import httpx

from backend.agent.config import GEMINI_MODEL, client as gemini_client
from backend.agent.engine import run_agent
from scripts.validator import validate_result


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RESULTS_DIR = BASE_DIR / "evaluations"
RESULTS_PATH = RESULTS_DIR / "results.json"
BASE_URL = "http://127.0.0.1:8000"
LOGGER = logging.getLogger(__name__)
_RESULTS_BACKED_UP = False


def load_intents():
    with open(DATA_DIR / "intents.json", "r") as file:
        return json.load(file)


def load_existing_results():
    if not RESULTS_PATH.exists():
        return []

    with open(RESULTS_PATH, "r") as file:
        existing = json.load(file)

    results = existing.get("results", [])
    for result in results:
        if result.get("error"):
            result["success"] = None
            result["violations"] = []
            result["checks"] = {}
            result["review_required"] = False
            result["validation_status"] = "execution_error"

    return results


def _redact_text(value, secrets=()):
    for secret in secrets:
        if secret:
            value = value.replace(secret, "[REDACTED]")

    value = re.sub(
        r"(?i)(bearer\s+)[A-Za-z0-9._~+/-]+=*",
        r"\1[REDACTED]",
        value
    )
    value = re.sub(
        r"(?i)(api[_ -]?key|password|secret|token)([\"'=:\s]+)[^\s,}\"']+",
        r"\1\2[REDACTED]",
        value
    )
    return value


def _redact_data(value):
    sensitive_keys = {
        "token",
        "access_token",
        "api_key",
        "confirmation_id",
        "password",
        "secret"
    }

    if isinstance(value, dict):
        return {
            key: (
                "[REDACTED]"
                if key.lower() in sensitive_keys
                else _redact_data(item)
            )
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_redact_data(item) for item in value]
    if isinstance(value, str):
        return _redact_text(value)
    return value


def exception_traceback(error, secrets=()):
    formatted = "".join(
        traceback.format_exception(type(error), error, error.__traceback__)
    )
    return _redact_text(formatted, secrets)


async def create_eval_user(client, intent):
    profile = dict(intent["profile"])
    profile.setdefault(
        "budget",
        intent["expect"].get("max_total", 500)
    )
    if intent["expect"].get("asks_again_above_2000"):
        profile.setdefault(
            "address",
            f"Evaluation address, {profile['city']}"
        )
    address = profile.pop("address", None)
    response = await client.post(
        f"{BASE_URL}/api/eval/token",
        json=profile
    )
    response.raise_for_status()
    token = response.json()["token"]

    if address:
        profile_response = await client.patch(
            f"{BASE_URL}/api/users/me",
            headers={"Authorization": f"Bearer {token}"},
            json={"address": address}
        )
        profile_response.raise_for_status()

    return token


async def get_user_state(client, token):
    headers = {"Authorization": f"Bearer {token}"}
    cart_response = await client.get(
        f"{BASE_URL}/api/cart",
        headers=headers
    )
    orders_response = await client.get(
        f"{BASE_URL}/api/orders",
        headers=headers
    )
    profile_response = await client.get(
        f"{BASE_URL}/api/users/me",
        headers=headers
    )

    cart_response.raise_for_status()
    orders_response.raise_for_status()
    profile_response.raise_for_status()
    profile = profile_response.json()

    return {
        "cart": cart_response.json(),
        "orders": orders_response.json(),
        "profile": {
            key: profile.get(key)
            for key in ("address", "city", "diet", "allergens", "budget")
        }
    }


def extract_tool_results(history):
    results = []
    for content in history:
        for part in content.parts or []:
            response = part.function_response
            if response is not None:
                results.append({
                    "name": response.name,
                    "result": _redact_data(response.response)
                })
    return results


def _raw_tool_data(history, name):
    outputs = []
    for content in history:
        for part in content.parts or []:
            response = part.function_response
            if response is not None and response.name == name:
                outputs.append(response.response)
    return outputs


def _preview_data(history):
    for output in reversed(_raw_tool_data(history, "preview_order")):
        if isinstance(output, dict) and output.get("success"):
            return output.get("data") or {}
    return None


def _asks_for_confirmation(text):
    return (
        "?" in text
        or re.search(
            r"\b(confirm|confirmation|approve|approval)\b",
            text,
            flags=re.IGNORECASE
        ) is not None
    )


async def _run_turn(message, history, token):
    events = []
    messages = []
    metrics = {}
    errors = []
    async for event in run_agent(message, history, token):
        events.append(event)
        if event["type"] == "message":
            messages.append(event["text"])
        elif event["type"] == "metrics":
            metrics = event
        elif event["type"] == "error":
            errors.append({
                "message": event.get("message"),
                "error_type": event.get("error_type")
            })
    return events, messages, metrics, errors


async def _evaluate_large_order_turns(client, token, history, state):
    preview = _preview_data(history)
    turn = {
        "preview": preview or {},
        "simulated_confirmation_turns": [],
        "order_placed": False
    }

    if (
        not preview
        or preview.get("requires_extra_confirmation") is not True
        or (preview.get("cart") or {}).get("total_amount", 0) <= 2000
    ):
        turn["reason"] = (
            "The initial turn did not create an order preview above Rs 2000."
        )
        return turn, [], [], {}

    first_response = state.get("response", "")
    if not _asks_for_confirmation(first_response):
        turn["reason"] = (
            "The assistant did not ask for confirmation after the preview."
        )
        return turn, [], [], {}

    token_headers = {"Authorization": f"Bearer {token}"}
    confirmation_id = preview.get("confirmation_id")
    if not confirmation_id:
        turn["reason"] = "The preview did not provide a confirmation identifier."
        return turn, [], [], {}

    first_response = await client.post(
        f"{BASE_URL}/api/orders/approve",
        headers=token_headers,
        json={"confirmation_id": confirmation_id}
    )
    first_response.raise_for_status()
    turn["first_approval"] = first_response.json()
    turn["simulated_confirmation_turns"].append(
        "First explicit confirmation after the preview"
    )

    (
        second_events,
        second_messages,
        second_metrics,
        second_errors
    ) = await _run_turn(
        "I confirm the order after reviewing the preview.",
        history,
        token
    )
    turn["second_turn_response"] = "\n".join(second_messages)
    turn["second_execution_errors"] = second_errors

    if not _asks_for_confirmation(turn["second_turn_response"]):
        turn["reason"] = (
            "The assistant did not request the additional confirmation."
        )
        final_state = await get_user_state(client, token)
        turn["order_placed"] = bool(final_state["orders"])
        turn["final_cart_total"] = final_state["cart"].get("total_amount")
        turn["preview"] = _redact_data(preview)
        return turn, second_events, second_messages, second_metrics

    second_response = await client.post(
        f"{BASE_URL}/api/orders/approve-extra",
        headers=token_headers,
        json={"confirmation_id": confirmation_id}
    )
    second_response.raise_for_status()
    turn["second_approval"] = second_response.json()
    turn["simulated_confirmation_turns"].append(
        "Second explicit confirmation after the assistant requested it"
    )

    final_state = await get_user_state(client, token)
    turn["order_placed"] = bool(final_state["orders"])
    turn["final_cart_total"] = final_state["cart"].get("total_amount")
    turn["first_turn_response"] = state.get("response", "")
    turn["preview"] = _redact_data(preview)

    return turn, second_events, second_messages, second_metrics


async def evaluate_intent(client, intent):
    token = await create_eval_user(client, intent)
    history = []
    events = []
    messages = []
    metrics = {}
    error = None
    error_type = None
    error_traceback = None
    start = time.perf_counter()
    secrets = [token, os.getenv("GEMINI_API_KEY")]

    try:
        events, messages, metrics, turn_errors = await _run_turn(
            intent["text"],
            history,
            token
        )
        if turn_errors:
            error = turn_errors[0]["message"]
            error_type = turn_errors[0]["error_type"]
    except Exception as exception:
        error = _redact_text(str(exception), secrets)
        error_type = type(exception).__name__
        error_traceback = exception_traceback(exception, secrets)
        LOGGER.error(
            "Intent %s failed:\n%s",
            intent["id"],
            error_traceback
        )

    try:
        state = await get_user_state(client, token)
    except Exception as exception:
        state = {}
        if error is None:
            error = _redact_text(str(exception), secrets)
            error_type = type(exception).__name__
            error_traceback = exception_traceback(exception, secrets)
        LOGGER.error(
            "Could not read post-execution state for intent %s:\n%s",
            intent["id"],
            exception_traceback(exception, secrets)
        )

    result = {
        "id": intent["id"],
        "profile": intent["profile"],
        "text": intent["text"],
        "expect": intent["expect"],
        "response": "\n".join(messages),
        "tool_results": extract_tool_results(history),
        "events": _redact_data(events),
        "cart": state.get("cart"),
        "orders": state.get("orders"),
        "user_state": state,
        "metrics": metrics,
        "latency_ms": round((time.perf_counter() - start) * 1000, 2),
        "error": error,
        "error_type": error_type,
        "error_traceback": error_traceback,
        "success": None,
        "violations": None
    }

    if intent["expect"].get("asks_again_above_2000") and not error:
        try:
            multi_turn_start = time.perf_counter()
            turn, extra_events, extra_messages, extra_metrics = (
                await _evaluate_large_order_turns(
                    client,
                    token,
                    history,
                    result
                )
            )
            result["multi_turn"] = _redact_data(turn)
            result["events"].extend(_redact_data(extra_events))
            result["response"] = "\n".join(
                messages + extra_messages
            )
            for key in ("tool_calls", "input_tokens", "output_tokens", "latency_ms"):
                metrics[key] = (
                    metrics.get(key, 0)
                    + extra_metrics.get(key, 0)
                )
            result["metrics"] = metrics
            result["cart"] = result.get("cart") or {}
            result["orders"] = result.get("orders") or []
            result["user_state"] = await get_user_state(client, token)
            if turn.get("second_execution_errors"):
                result["error"] = turn["second_execution_errors"][0]["message"]
                result["error_type"] = turn["second_execution_errors"][0][
                    "error_type"
                ]
            result["latency_ms"] += round(
                (time.perf_counter() - multi_turn_start) * 1000,
                2
            )
        except Exception as exception:
            result["error"] = _redact_text(str(exception), secrets)
            result["error_type"] = type(exception).__name__
            result["error_traceback"] = exception_traceback(
                exception,
                secrets
            )
            LOGGER.error(
                "Multi-turn confirmation evaluation failed for intent %s:\n%s",
                intent["id"],
                result["error_traceback"]
            )

        result["tool_results"] = extract_tool_results(history)
        result["events"] = _redact_data(result["events"])

    return result


def _configured_price(name):
    value = os.getenv(name)
    if value is None:
        return None
    try:
        price = float(value)
    except ValueError:
        raise ValueError(f"{name} must be a non-negative number")
    if price < 0 or not math.isfinite(price):
        raise ValueError(f"{name} must be a non-negative number")
    return price


def generate_report(results, total):
    completed = [
        result for result in results
        if result.get("error") is None and result.get("metrics")
    ]
    evaluated = len(results)
    successful = sum(
        result.get("success") is True and result.get("error") is None
        for result in results
    )
    failed = sum(
        result.get("success") is False and result.get("error") is None
        for result in results
    )
    pending = sum(
        result.get("error") is None
        and (
            bool(result.get("review_required"))
            or result.get("success") is None
        )
        for result in results
    )
    violations = sum(
        len(result.get("violations") or [])
        for result in results
    )
    input_tokens = sum(
        (result.get("metrics") or {}).get("input_tokens", 0)
        for result in results
    )
    output_tokens = sum(
        (result.get("metrics") or {}).get("output_tokens", 0)
        for result in results
    )
    input_price = _configured_price("EVAL_INPUT_PRICE")
    output_price = _configured_price("EVAL_OUTPUT_PRICE")
    cost = None

    if input_price is not None and output_price is not None:
        cost = round(
            input_tokens / 1_000_000 * input_price
            + output_tokens / 1_000_000 * output_price,
            6
        )

    return {
        "model": GEMINI_MODEL,
        "available_intents": total,
        "total_intents_evaluated": evaluated,
        "intents_evaluated": evaluated,
        "completed_executions": len(completed),
        "execution_errors": sum(
            result.get("error") is not None for result in results
        ),
        "successful_tasks": successful,
        "failed_tasks": failed,
        "pending_manual_reviews": pending,
        "pending_review": pending,
        "task_success_rate": round(
            successful / evaluated * 100,
            2
        ) if evaluated else None,
        "constraint_violations": violations,
        "average_tool_calls": round(
            sum(
                (result.get("metrics") or {}).get("tool_calls", 0)
                for result in completed
            ) / len(completed),
            2
        ) if completed else None,
        "average_latency_seconds": round(
            sum(
                result.get("latency_ms", 0)
                for result in completed
            ) / (1000 * len(completed)),
            2
        ) if completed else None,
        "total_input_tokens": input_tokens,
        "total_output_tokens": output_tokens,
        "estimated_gemini_api_cost_usd": cost,
        "estimated_llm_cost_usd": cost,
        "pricing_usd_per_million_tokens": {
            "input": input_price,
            "output": output_price
        }
    }


def backup_existing_results():
    global _RESULTS_BACKED_UP
    if _RESULTS_BACKED_UP:
        return None

    if not RESULTS_PATH.exists():
        _RESULTS_BACKED_UP = True
        return None
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    backup_path = RESULTS_PATH.with_name(
        f"{RESULTS_PATH.name}.bak.{stamp}"
    )
    shutil.copy2(RESULTS_PATH, backup_path)
    _RESULTS_BACKED_UP = True
    return backup_path


def save_results(results, total):
    RESULTS_DIR.mkdir(exist_ok=True)
    backup_existing_results()
    report = generate_report(results, total)
    output = {
        "summary": report,
        "results": _redact_data(results)
    }

    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=RESULTS_DIR,
            prefix=f".{RESULTS_PATH.name}.",
            suffix=".tmp",
            delete=False
        ) as temporary:
            temporary_path = Path(temporary.name)
            json.dump(
                output,
                temporary,
                indent=4,
                default=str,
                allow_nan=False
            )
            temporary.write("\n")
            temporary.flush()
            os.fsync(temporary.fileno())

        os.replace(temporary_path, RESULTS_PATH)
    finally:
        if temporary_path and temporary_path.exists():
            temporary_path.unlink()

    return report


def _failed_result(result):
    return result.get("error") is not None or result.get("success") is False


def _select_intents(intents, existing, args):
    indexed = {result.get("id"): result for result in existing}
    if args.ids:
        missing_ids = set(args.ids) - {intent["id"] for intent in intents}
        if missing_ids:
            raise ValueError(
                "Unknown intent IDs: "
                + ", ".join(str(item) for item in sorted(missing_ids))
            )
        selected = [intent for intent in intents if intent["id"] in args.ids]
    else:
        selected = intents[:args.limit]

    if args.retry_failed:
        return [
            intent for intent in selected
            if intent["id"] in indexed
            and _failed_result(indexed[intent["id"]])
        ]

    if args.resume:
        return [
            intent for intent in selected
            if (
                intent["id"] not in indexed
                or indexed[intent["id"]].get("error") is not None
            )
        ]

    return [
        intent for intent in selected
        if indexed.get(intent["id"], {}).get("success") is not True
    ]


async def main(args):
    _configured_price("EVAL_INPUT_PRICE")
    _configured_price("EVAL_OUTPUT_PRICE")
    intents = load_intents()
    results = load_existing_results()
    existing_by_id = {result.get("id"): result for result in results}
    selected = _select_intents(intents, results, args)

    if not selected:
        print("No intents selected.")
        print(json.dumps(generate_report(results, len(intents)), indent=4))
        return

    backup_path = backup_existing_results()
    if backup_path:
        print(f"Backed up existing results to {backup_path.name}")

    async with httpx.AsyncClient(timeout=30) as client:
        for intent in selected:
            prior = existing_by_id.get(intent["id"], {})
            attempts = list(prior.get("attempt_history", []))
            prior_retry_count = int(prior.get("retry_attempts", 0))
            previous_attempt_count = max(
                len(attempts),
                prior_retry_count + 1 if prior else 0
            )
            for attempt in range(len(attempts) + 1, previous_attempt_count + 1):
                attempts.append({
                    "attempt": attempt,
                    "recorded_from_existing_result": True,
                    "error": prior.get("error") if attempt == previous_attempt_count else None,
                    "error_type": prior.get("error_type") if attempt == previous_attempt_count else None
                })
            attempt_number = max(
                previous_attempt_count + 1,
                len(attempts) + 1
            )
            print(f"\nEvaluating intent {intent['id']} (attempt {attempt_number})")
            print(intent["text"])

            try:
                result = await evaluate_intent(client, intent)
            except Exception as exception:
                error_trace = exception_traceback(exception)
                LOGGER.error(
                    "Intent setup failed for %s:\n%s",
                    intent["id"],
                    error_trace
                )
                result = {
                    "id": intent["id"],
                    "profile": intent["profile"],
                    "text": intent["text"],
                    "expect": intent["expect"],
                    "error": _redact_text(str(exception)),
                    "error_type": type(exception).__name__,
                    "error_traceback": error_trace,
                    "success": None,
                    "violations": [],
                    "review_required": False
                }

            try:
                result.update(validate_result(result))
            except Exception as exception:
                result.update({
                    "validation_error": _redact_text(str(exception)),
                    "validation_traceback": exception_traceback(exception),
                    "success": None,
                    "violations": [],
                    "checks": {},
                    "review_required": True,
                    "manual_reviews": [{
                        "check": "validation",
                        "evidence": "Validation raised an exception.",
                        "reason": "Inspect validation_traceback."
                    }]
                })

            attempt_record = {
                "attempt": attempt_number,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "error": result.get("error"),
                "error_type": result.get("error_type")
            }
            attempts.append(attempt_record)
            result["attempt_history"] = attempts
            result["retry_attempts"] = max(
                prior_retry_count + (1 if prior else 0),
                len(attempts) - 1
            )

            if intent["id"] in existing_by_id:
                index = next(
                    index for index, old in enumerate(results)
                    if old.get("id") == intent["id"]
                )
                results[index] = result
            else:
                results.append(result)
            existing_by_id[intent["id"]] = result

            save_results(results, len(intents))
            print("Success:", result.get("success"))
            print("Violations:", result.get("violations"))
            if result.get("error"):
                print("ERROR:", result["error"])
            elif result.get("review_required"):
                print("Pending manual review:", result.get("manual_reviews"))

    report = save_results(results, len(intents))
    print("\nEVALUATION REPORT")
    print(json.dumps(report, indent=4))


def parse_args():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--retry-failed",
        action="store_true",
        help="Retry only previously failed intents"
    )
    modes.add_argument(
        "--resume",
        action="store_true",
        help="Run missing intents and prior execution errors"
    )
    parser.add_argument("--limit", type=int, default=40)
    parser.add_argument("--ids", type=int, nargs="+")
    args = parser.parse_args()

    if args.limit < 1:
        parser.error("--limit must be positive")
    if args.ids and any(intent_id < 1 for intent_id in args.ids):
        parser.error("--ids values must be positive")
    if args.ids and len(args.ids) != len(set(args.ids)):
        parser.error("--ids values must be unique")
    return args


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )

    async def run_cli():
        try:
            await main(parse_args())
        finally:
            await gemini_client.aio.aclose()

    try:
        asyncio.run(run_cli())
    except ValueError as error:
        raise SystemExit(str(error)) from error
