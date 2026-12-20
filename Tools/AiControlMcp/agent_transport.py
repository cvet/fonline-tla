#!/usr/bin/env python3
"""fonline-agent/1 client for the TLA bridge tools.

The TLA bridge (``Scripts/AiControl.fos``) runs on the Engine agent host of a client: it
publishes its observation as the resource ``tla://observation``, pushes its events with the
topics ``tla.<type>`` and serves each command as the tool ``tla.<type>``. This module speaks
the Engine agent protocol and returns the result shapes the TLA tools were written
against (``ping``, ``status``, ``observe``, ``events`` and ``act``), so the MCP adapter, the
runners and their tests keep one vocabulary. See ``Docs/AiControlProtocol.md``.
"""

from __future__ import annotations

import json
import socket
from typing import Any

PROTOCOL_VERSION = "fonline-agent/1"
REQUESTED_SCOPES = ["observe", "control", "develop", "operate"]
OBSERVATION_URI = "tla://observation"
TLA_TOPIC = "tla"
TLA_PREFIX = "tla."
IDENT_SLOTS = ("targetId", "itemId", "auxId")
MAX_EVENT_LIMIT = 500
DEFAULT_EVENT_LIMIT = 100
ERROR_NOT_FOUND = -32004
SCRIPT_HANDLER_FAILURE = "Script tool handler failed"
# The former bridge reported every classified log line except warnings as runtime_exception
RUNTIME_EXCEPTION_CATEGORIES = {"script_exception", "assertion", "fatal", "exception", "error"}


class AgentProtocolError(Exception):
    """A JSON-RPC error that ended the handshake; ``response`` is the full error response."""

    def __init__(self, response: dict[str, Any]) -> None:
        error = response.get("error") if isinstance(response.get("error"), dict) else {}
        super().__init__(str(error.get("message", "agent protocol error")))
        self.response = response


class AgentConnection:
    """One TCP connection to an agent host with a completed ``initialize`` handshake."""

    def __init__(self, host: str, port: int, token: str = "", timeout: float = 3.0) -> None:
        self._sock = socket.create_connection((host, port), timeout=timeout)
        self._sock.settimeout(timeout)
        self._file = self._sock.makefile("rwb")
        self._next_id = 1

        params: dict[str, Any] = {"protocolVersion": PROTOCOL_VERSION, "scopes": list(REQUESTED_SCOPES)}
        if token:
            params["token"] = token

        response = self.request("initialize", params)
        if "error" in response:
            self.close()
            raise AgentProtocolError(response)
        self.session = response.get("result", {})

    def request(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        request_id = self._next_id
        self._next_id += 1
        line = json.dumps({"jsonrpc": "2.0", "id": request_id, "method": method, "params": params or {}}, ensure_ascii=False, separators=(",", ":"))
        self._file.write((line + "\n").encode("utf-8"))
        self._file.flush()

        reply = self._file.readline()
        if not reply:
            return error_response(request_id, -32000, "Agent host closed the connection")
        return json.loads(reply.decode("utf-8"))

    def close(self) -> None:
        for closer in (self._file.close, self._sock.close):
            try:
                closer()
            except OSError:
                pass

    def __enter__(self) -> "AgentConnection":
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()


def error_response(request_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def result_response(request_id: Any, result: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def bridge_request(host: str, port: int, token: str, timeout: float, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    """Run one bridge method on a fresh connection, as the former line protocol did per request."""
    try:
        connection = AgentConnection(host, port, token, timeout)
    except AgentProtocolError as exc:
        return exc.response

    with connection:
        return bridge_call(connection, method, params or {})


def bridge_call(connection: AgentConnection, method: str, params: dict[str, Any]) -> dict[str, Any]:
    """Translate a bridge method to fonline-agent/1 and shape the reply like the former bridge."""
    if method == "observe":
        return observe(connection)
    if method == "events":
        return read_events(connection, params)
    if method == "act":
        return act(connection, params)
    if method == "status":
        return status(connection)
    return connection.request(method, params)


def observe(connection: AgentConnection) -> dict[str, Any]:
    response = connection.request("resources/read", {"uri": OBSERVATION_URI})
    error = response.get("error")
    if isinstance(error, dict) and error.get("code") == ERROR_NOT_FOUND:
        # The client publishes its first observation on its first frame
        return result_response(response.get("id"), {"observationSeq": 0, "observation": {}})
    if error is not None:
        return response

    result = response.get("result", {})
    observation = result.get("json")
    return result_response(response.get("id"), {"observationSeq": result.get("seq", 0), "observation": observation if isinstance(observation, dict) else {}})


def read_events(connection: AgentConnection, params: dict[str, Any]) -> dict[str, Any]:
    limit = params.get("limit", DEFAULT_EVENT_LIMIT)
    query: dict[str, Any] = {
        "afterSeq": int(params.get("afterSeq", 0) or 0),
        "limit": max(1, min(int(limit if limit is not None else DEFAULT_EVENT_LIMIT), MAX_EVENT_LIMIT)),
        "topics": [TLA_TOPIC, "app.log", "operation.completed"],
    }
    response = connection.request("events/read", query)
    if "error" in response:
        return response

    result = response.get("result", {})
    events = []
    for entry in result.get("events") or []:
        event = translate_event(entry)
        if event is not None:
            events.append({"seq": entry.get("seq"), "event": event})
    return result_response(response.get("id"), {"latestSeq": result.get("latestSeq", 0), "oldestSeq": result.get("oldestSeq", 0), "events": events})


def translate_event(entry: dict[str, Any]) -> dict[str, Any] | None:
    topic = str(entry.get("topic", ""))
    data = entry.get("data")

    if topic.startswith(TLA_PREFIX):
        return data if isinstance(data, dict) else {"type": topic[len(TLA_PREFIX) :], "data": data}

    if topic == "app.log" and isinstance(data, dict):
        if data.get("category") not in RUNTIME_EXCEPTION_CATEGORIES:
            return None
        message = str(data.get("message", ""))
        return {
            "type": "runtime_exception",
            "source": "engine_log",
            "level": data.get("level"),
            "category": data.get("category"),
            "message": message,
            "raw": message,
            "hasStackTrace": bool(data.get("hasStackTrace", False)),
        }

    # A command handler that threw never reaches its own command_completed event
    if topic == "operation.completed" and isinstance(data, dict):
        tool = str(data.get("tool", ""))
        if tool.startswith(TLA_PREFIX) and data.get("success") is False and str(data.get("error", "")).startswith(SCRIPT_HANDLER_FAILURE):
            return {
                "type": "command_completed",
                "commandSeq": data.get("operationId"),
                "commandType": tool[len(TLA_PREFIX) :],
                "success": False,
                "message": str(data.get("error", "")),
            }

    return None


def command_arguments(command: dict[str, Any]) -> dict[str, Any]:
    arguments = {key: value for key, value in command.items() if key != "type"}
    # The script JSON reader keeps 32-bit integers, so 64-bit identifiers travel as decimal strings
    for slot in IDENT_SLOTS:
        value = arguments.get(slot)
        if isinstance(value, int) and not isinstance(value, bool):
            arguments[slot] = str(value)
    return arguments


def act(connection: AgentConnection, command: dict[str, Any]) -> dict[str, Any]:
    command_type = command.get("type")
    if not isinstance(command_type, str) or not command_type:
        return error_response(None, -32602, "Missing command type")

    response = connection.request("tools/call", {"name": TLA_PREFIX + command_type, "arguments": command_arguments(command), "waitMs": 0})
    error = response.get("error")
    if isinstance(error, dict):
        if error.get("code") == ERROR_NOT_FOUND:
            return error_response(response.get("id"), ERROR_NOT_FOUND, f"unsupported:{command_type}")
        return response

    operation = response.get("result", {})
    return result_response(response.get("id"), {"accepted": True, "commandSeq": operation.get("operationId"), "operation": operation})


def status(connection: AgentConnection) -> dict[str, Any]:
    response = connection.request("status")
    if "error" in response:
        return response

    host_status = response.get("result", {})
    observation_seq = 0
    resources = connection.request("resources/list")
    for resource in resources.get("result", {}).get("resources") or []:
        if resource.get("uri") == OBSERVATION_URI:
            observation_seq = resource.get("seq", 0)

    return result_response(
        response.get("id"),
        {
            "running": host_status.get("running"),
            "ready": host_status.get("ready"),
            "host": host_status.get("host"),
            "port": host_status.get("port"),
            "queuedCommands": host_status.get("queuedMainLoop"),
            "maxQueuedCommands": host_status.get("maxQueuedOperations"),
            "events": host_status.get("events"),
            "maxEvents": host_status.get("maxEvents"),
            "observationSeq": observation_seq,
            "lastError": host_status.get("lastError", ""),
            "agent": host_status,
        },
    )
