#!/usr/bin/env python3
"""Tests for the fonline-agent/1 transport that keeps the TLA bridge method shapes."""

from __future__ import annotations

import json
import socket
import sys
import threading
import unittest
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import agent_transport as transport  # noqa: E402 - sibling tool module


class FakeAgentHost:
    """Minimal loopback agent host: NDJSON JSON-RPC with initialize first, like the Engine host."""

    def __init__(self, token: str = "") -> None:
        self.token = token
        self.calls: list[dict[str, Any]] = []
        self.observation: dict[str, Any] | None = None
        self.events: list[dict[str, Any]] = []
        self.known_tools = {"tla.move_to_hex", "tla.talk_to"}
        self._server = socket.create_server(("127.0.0.1", 0))
        self.port = self._server.getsockname()[1]
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    def close(self) -> None:
        self._server.close()

    def _serve(self) -> None:
        while True:
            try:
                conn, _ = self._server.accept()
            except OSError:
                return
            threading.Thread(target=self._handle, args=(conn,), daemon=True).start()

    def _handle(self, conn: socket.socket) -> None:
        with conn, conn.makefile("rwb") as file:
            initialized = False
            for line in file:
                request = json.loads(line.decode("utf-8"))
                self.calls.append(request)
                response = self._dispatch(request, initialized)
                if request["method"] == "initialize" and "result" in response:
                    initialized = True
                file.write((json.dumps(response) + "\n").encode("utf-8"))
                file.flush()

    def _dispatch(self, request: dict[str, Any], initialized: bool) -> dict[str, Any]:
        request_id = request["id"]
        method = request["method"]
        params = request.get("params", {})

        if method == "initialize":
            if params.get("protocolVersion") != transport.PROTOCOL_VERSION:
                return transport.error_response(request_id, -32600, "Unsupported protocol version")
            if self.token and params.get("token") != self.token:
                return transport.error_response(request_id, -32001, "Invalid token")
            return transport.result_response(request_id, {"protocolVersion": transport.PROTOCOL_VERSION, "grantedScopes": params.get("scopes", [])})
        if not initialized:
            return transport.error_response(request_id, -32001, "Not initialized")
        if method == "ping":
            return transport.result_response(request_id, {"ok": True})
        if method == "resources/read":
            if self.observation is None:
                return transport.error_response(request_id, transport.ERROR_NOT_FOUND, "Resource not published")
            return transport.result_response(request_id, {"uri": params["uri"], "mimeType": "application/json", "seq": 7, "timedOut": False, "json": self.observation})
        if method == "resources/list":
            return transport.result_response(request_id, {"resources": [{"uri": transport.OBSERVATION_URI, "seq": 7}]})
        if method == "events/read":
            after = params.get("afterSeq", 0)
            events = [event for event in self.events if event["seq"] > after][: params.get("limit", 100)]
            return transport.result_response(request_id, {"latestSeq": 40, "oldestSeq": 1, "events": events})
        if method == "tools/call":
            if params["name"] not in self.known_tools:
                return transport.error_response(request_id, transport.ERROR_NOT_FOUND, "Tool not found: " + params["name"])
            return transport.result_response(request_id, {"operationId": 12, "tool": params["name"], "status": "queued", "success": False})
        if method == "status":
            return transport.result_response(request_id, {"running": True, "ready": True, "host": "127.0.0.1", "port": self.port, "queuedMainLoop": 2, "maxQueuedOperations": 64, "events": 40, "maxEvents": 512, "lastError": ""})
        return transport.error_response(request_id, -32601, "Method not found")


class AgentTransportTests(unittest.TestCase):
    def setUp(self) -> None:
        self.host = FakeAgentHost(token="secret")
        self.addCleanup(self.host.close)

    def request(self, method: str, params: dict[str, Any] | None = None, token: str = "secret") -> dict[str, Any]:
        return transport.bridge_request("127.0.0.1", self.host.port, token, 2.0, method, params)

    def test_initialize_requests_every_scope_with_the_token(self) -> None:
        self.assertEqual(self.request("ping")["result"], {"ok": True})
        initialize = self.host.calls[0]
        self.assertEqual(initialize["method"], "initialize")
        self.assertEqual(initialize["params"]["scopes"], transport.REQUESTED_SCOPES)
        self.assertEqual(initialize["params"]["token"], "secret")

    def test_rejected_token_returns_the_handshake_error(self) -> None:
        response = self.request("ping", token="wrong")
        self.assertEqual(response["error"]["code"], -32001)

    def test_observe_reads_the_observation_resource(self) -> None:
        self.assertEqual(self.request("observe")["result"], {"observationSeq": 0, "observation": {}})
        self.host.observation = {"schemaVersion": 1, "hasChosen": True}
        self.assertEqual(self.request("observe")["result"], {"observationSeq": 7, "observation": {"schemaVersion": 1, "hasChosen": True}})

    def test_events_keep_the_former_shape_and_filter_host_topics(self) -> None:
        self.host.events = [
            {"seq": 3, "topic": "tla.critter_in", "uptimeMs": 1, "data": {"type": "critter_in", "critter": {"id": 5}}},
            {"seq": 4, "topic": "app.log", "uptimeMs": 2, "data": {"level": "error", "category": "script_exception", "message": "boom", "hasStackTrace": True}},
            {"seq": 5, "topic": "app.log", "uptimeMs": 3, "data": {"level": "warning", "category": "warning", "message": "slow"}},
            {"seq": 6, "topic": "operation.completed", "uptimeMs": 4, "data": {"operationId": 9, "tool": "tla.talk_to", "status": "failed", "success": False, "error": "Script tool handler failed"}},
            {"seq": 7, "topic": "operation.completed", "uptimeMs": 5, "data": {"operationId": 10, "tool": "tla.talk_to", "status": "completed", "success": True}},
        ]
        result = self.request("events", {"afterSeq": 2, "limit": 9999})["result"]
        query = self.host.calls[-1]["params"]
        self.assertEqual(query["limit"], transport.MAX_EVENT_LIMIT)
        self.assertEqual(query["topics"], ["tla", "app.log", "operation.completed"])
        self.assertEqual(result["latestSeq"], 40)
        self.assertEqual([entry["seq"] for entry in result["events"]], [3, 4, 6])
        self.assertEqual(result["events"][0]["event"], {"type": "critter_in", "critter": {"id": 5}})
        self.assertEqual(result["events"][1]["event"]["type"], "runtime_exception")
        self.assertEqual(result["events"][1]["event"]["category"], "script_exception")
        self.assertEqual(result["events"][2]["event"], {"type": "command_completed", "commandSeq": 9, "commandType": "talk_to", "success": False, "message": "Script tool handler failed"})

    def test_act_calls_the_command_tool_without_waiting(self) -> None:
        result = self.request("act", {"type": "talk_to", "targetId": 123456789012, "append": False})["result"]
        call = self.host.calls[-1]
        self.assertEqual(call["method"], "tools/call")
        self.assertEqual(call["params"]["name"], "tla.talk_to")
        self.assertEqual(call["params"]["waitMs"], 0)
        self.assertEqual(call["params"]["arguments"], {"targetId": "123456789012", "append": False})
        self.assertTrue(result["accepted"])
        self.assertEqual(result["commandSeq"], 12)

    def test_act_reports_unknown_commands_as_unsupported(self) -> None:
        response = self.request("act", {"type": "global_move_to"})
        self.assertEqual(response["error"], {"code": transport.ERROR_NOT_FOUND, "message": "unsupported:global_move_to"})
        self.assertEqual(self.request("act", {})["error"]["code"], -32602)

    def test_status_maps_host_fields(self) -> None:
        result = self.request("status")["result"]
        self.assertEqual(result["queuedCommands"], 2)
        self.assertEqual(result["maxQueuedCommands"], 64)
        self.assertEqual(result["observationSeq"], 7)
        self.assertTrue(result["agent"]["ready"])


class LaunchEndpointTests(unittest.TestCase):
    def setUp(self) -> None:
        import ai_control_mcp as mcp

        self.mcp = mcp
        self.bridge = mcp.Bridge("127.0.0.1", 43011, "secret", 1.0, Path(__file__).resolve().parents[2])
        self.orchestrator = self.bridge.orchestrator

    def test_launch_settings_use_the_agent_group(self) -> None:
        settings = self.orchestrator.launch_settings(self.bridge, "client", {})
        self.assertTrue(settings["Agent.Enabled"])
        self.assertEqual(settings["Agent.Port"], 43011)
        self.assertEqual(settings["Agent.Tokens"], "tla:observe,control,develop,operate:secret")
        self.assertNotIn("AiControl.Enabled", settings)
        self.assertEqual(self.mcp.agent_token_secret("other:observe:x tla:observe:a:b"), "a:b")

    def test_embedded_clients_follow_the_engine_port_rule(self) -> None:
        settings = self.orchestrator.launch_settings(self.bridge, "server_headless", {"clientCount": 2})
        endpoints = self.orchestrator.build_endpoints(self.bridge, "server_headless", {"clientCount": 2}, settings)
        self.assertEqual([(endpoint["port"], endpoint["clientIndex"]) for endpoint in endpoints], [(43012, 1), (43013, 2)])
        self.assertEqual({endpoint["token"] for endpoint in endpoints}, {"secret"})
        client = self.orchestrator.build_endpoints(self.bridge, "client", {}, self.orchestrator.launch_settings(self.bridge, "client", {}))
        self.assertEqual([endpoint["port"] for endpoint in client], [43011])


if __name__ == "__main__":
    unittest.main()
