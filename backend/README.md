# Backend scaffold

This folder contains an optional FastAPI mock server for the take-home assignment.

Run locally:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn mock_server:app --reload --port 8000
```

OpenAPI UI:

```text
http://localhost:8000/docs
```

Example command intent:

```bash
curl -X POST http://localhost:8000/api/process-instances/pi-wall-panel-001/commands \
  -H 'Content-Type: application/json' \
  -H 'X-Mock-Role: supervisor' \
  -H 'X-Correlation-Id: corr-demo-001' \
  -H 'Idempotency-Key: idem-demo-001' \
  -d '{
    "command_type":"ACKNOWLEDGE_INCIDENT",
    "target":{"process_instance_id":"pi-wall-panel-001","activity_id":"Activity_QualityGatePrep","incident_id":"inc-001"},
    "reason":"Supervisor acknowledged the mock incident.",
    "client_observed_version":7
  }'
```

This mock server is not a production design. It is a scaffold to make the assignment self-contained.
