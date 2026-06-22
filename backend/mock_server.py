from __future__ import annotations

import asyncio
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, Header, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "mock-data"

app = FastAPI(title="FactoryOS ENT.IEDP.UX BPMN Execution Monitor Mock API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

AUDIT_EVENTS: list[dict[str, Any]] = []
IDEMPOTENCY: dict[str, dict[str, Any]] = {}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def load_json(name: str) -> Any:
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def role_permissions(role: str) -> list[str]:
    return {
        "viewer": ["process.read", "service.read"],
        "operator": ["process.read", "service.read", "command.request_diagnostics"],
        "supervisor": ["process.read", "service.read", "command.request_diagnostics", "command.acknowledge_incident", "command.retry_activity"],
        "platform_admin": ["process.read", "service.read", "command.request_diagnostics", "command.acknowledge_incident", "command.retry_activity", "admin.read"],
    }.get(role, ["process.read", "service.read"])


def require_permission(role: str, command_type: str) -> None:
    required = {
        "REQUEST_DIAGNOSTICS": "command.request_diagnostics",
        "ACKNOWLEDGE_INCIDENT": "command.acknowledge_incident",
        "RETRY_ACTIVITY": "command.retry_activity",
    }[command_type]
    if required not in role_permissions(role):
        raise HTTPException(
            status_code=403,
            detail={
                "type": "https://factoryos.example/problems/forbidden",
                "title": "Forbidden",
                "status": 403,
                "detail": f"Role '{role}' is not allowed to execute {command_type}.",
            },
        )


class CommandTarget(BaseModel):
    process_instance_id: str
    activity_id: str | None = None
    incident_id: str | None = None


class CommandIntentRequest(BaseModel):
    command_type: Literal["REQUEST_DIAGNOSTICS", "ACKNOWLEDGE_INCIDENT", "RETRY_ACTIVITY"]
    target: CommandTarget
    reason: str = Field(min_length=4, max_length=500)
    client_observed_version: int = Field(ge=0)


@app.get("/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "service": "ux-bpmn-mock-bff", "time": now_iso()}


@app.get("/api/session")
def session(x_mock_role: str = Header(default="viewer")) -> dict[str, Any]:
    role = x_mock_role if x_mock_role in {"viewer", "operator", "supervisor", "platform_admin"} else "viewer"
    return {
        "actor_id": f"mock-{role}-001",
        "role": role,
        "tenant_id": "tenant-a",
        "site_id": "plant-01",
        "permissions": role_permissions(role),
    }


@app.get("/api/services")
def list_services() -> dict[str, Any]:
    return load_json("services.json")


@app.get("/api/services/{service_id}")
def get_service(service_id: str) -> dict[str, Any]:
    for service in load_json("services.json")["items"]:
        if service["service_id"] == service_id:
            return {
                **service,
                "slo": {"availability_target": "99.5%", "latency_p95_ms": 250},
                "dependencies": ["ENT.IEDP.IC.EVENT-FABRIC", "ENT.IEDP.OBS", "ENT.IEDP.SEC"],
            }
    raise HTTPException(status_code=404, detail="Service not found")


@app.get("/api/services/{service_id}/events")
def list_service_events(service_id: str, limit: int = 50) -> dict[str, Any]:
    snapshot = load_json("process_instance_snapshot.json")
    return {"items": snapshot["events"][:limit]}


@app.get("/api/process-definitions")
def list_definitions() -> dict[str, Any]:
    return {"items": load_json("processes.json")["definitions"]}


@app.get("/api/process-instances")
def list_instances() -> dict[str, Any]:
    return {"items": load_json("processes.json")["instances"]}


@app.get("/api/process-instances/{instance_id}")
def get_instance(instance_id: str) -> dict[str, Any]:
    for item in load_json("processes.json")["instances"]:
        if item["instance_id"] == instance_id:
            return item
    raise HTTPException(status_code=404, detail="Process instance not found")


@app.get("/api/process-instances/{instance_id}/diagram")
def get_diagram(instance_id: str) -> dict[str, Any]:
    return {
        "instance_id": instance_id,
        "definition_id": "pd-wall-panel-prep-v1",
        "bpmn_xml": (DATA / "bpmn" / "order-assembly-v1.bpmn").read_text(encoding="utf-8"),
    }


@app.get("/api/process-instances/{instance_id}/snapshot")
def get_snapshot(instance_id: str) -> dict[str, Any]:
    snap = load_json("process_instance_snapshot.json")
    if snap["instance_id"] != instance_id:
        raise HTTPException(status_code=404, detail="Snapshot not found")
    return snap


@app.post("/api/process-instances/{instance_id}/commands", status_code=202)
def submit_command(
    instance_id: str,
    body: CommandIntentRequest,
    x_mock_role: str = Header(default="viewer"),
    x_correlation_id: str | None = Header(default=None),
    idempotency_key: str = Header(..., alias="Idempotency-Key"),
) -> dict[str, Any]:
    correlation_id = x_correlation_id or str(uuid.uuid4())
    role = x_mock_role if x_mock_role in {"viewer", "operator", "supervisor", "platform_admin"} else "viewer"

    if body.target.process_instance_id != instance_id:
        raise HTTPException(status_code=400, detail="target.process_instance_id must match path instance_id")

    if idempotency_key in IDEMPOTENCY:
        return {**IDEMPOTENCY[idempotency_key], "status": "duplicate"}

    try:
        require_permission(role, body.command_type)
        decision = "allow"
    except HTTPException:
        audit_ref = f"audit-{uuid.uuid4().hex[:8]}"
        AUDIT_EVENTS.append({
            "audit_ref": audit_ref,
            "action": body.command_type,
            "actor_id": f"mock-{role}-001",
            "role": role,
            "decision": "deny",
            "reason": "Role not permitted",
            "event_time": now_iso(),
            "correlation_id": correlation_id,
            "idempotency_key": idempotency_key,
        })
        raise

    audit_ref = f"audit-{uuid.uuid4().hex[:8]}"
    response = {
        "command_id": f"cmd-{uuid.uuid4().hex[:8]}",
        "status": "accepted",
        "correlation_id": correlation_id,
        "audit_ref": audit_ref,
        "message": "Command intent accepted for simulated processing.",
    }
    AUDIT_EVENTS.append({
        "audit_ref": audit_ref,
        "action": body.command_type,
        "actor_id": f"mock-{role}-001",
        "role": role,
        "decision": decision,
        "reason": body.reason,
        "event_time": now_iso(),
        "correlation_id": correlation_id,
        "idempotency_key": idempotency_key,
    })
    IDEMPOTENCY[idempotency_key] = response
    return response


@app.get("/api/audit-events")
def list_audit_events(correlation_id: str | None = None) -> dict[str, Any]:
    items = AUDIT_EVENTS
    if correlation_id:
        items = [item for item in items if item["correlation_id"] == correlation_id]
    return {"items": items}


@app.websocket("/ws/execution/{instance_id}")
async def ws_execution(websocket: WebSocket, instance_id: str) -> None:
    await websocket.accept()
    try:
        snap = load_json("process_instance_snapshot.json")
        await websocket.send_json(snap)
        version = snap["version"]
        while True:
            await asyncio.sleep(2.0)
            version += 1
            await websocket.send_json({
                "type": "delta",
                "instance_id": instance_id,
                "version": version,
                "cursor": f"cur-{version:04d}",
                "changes": [
                    {
                        "change_type": "event_appended",
                        "event": {
                            "event_id": f"evt-ws-{version}",
                            "event_type": "activity_started" if version % 2 else "service_status_changed",
                            "event_time": now_iso(),
                            "severity": "info",
                            "message": f"Mock realtime update {version}",
                            "element_id": "Activity_QualityGatePrep",
                            "correlation_id": f"corr-ws-{version}",
                        },
                    }
                ],
            })
    except WebSocketDisconnect:
        return
