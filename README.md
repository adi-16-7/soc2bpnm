# SOP → BPMN 2.0 Converter

A small prototype that converts SOP-style steps into BPMN 2.0 XML and renders them with a browser UI. It supports text input and file uploads (`.docx`, `.txt`, `.pdf`). The app ships with a FastAPI backend, a React frontend, Docker setup, and an Nginx reverse proxy for a single origin.

## How It Works

- Parser maps SOP lines to a minimal internal process model of nodes and flows.
- Generator produces BPMN 2.0 XML and BPMN DI (layout + waypoints).
- Web UI previews the diagram via `bpmn-js` and allows panning/zooming, fitting, and BPMN download.

### Internal Model
- Node: `id`, `name`, `type` (`startEvent`, `endEvent`, `task`, `exclusiveGateway`). See `sop2bpmn/model.py:5`.
- SequenceFlow: directed edge with optional `name` for labels like “Yes/No”. See `sop2bpmn/model.py:12`.
- ProcessModel: lists of nodes and flows. See `sop2bpmn/model.py:19`.

### Mapping SOP → Model
- Linear steps create tasks, decisions create an exclusive gateway with two branches (Yes/No).
- A `StartEvent` is prepended and an `EndEvent` is appended, with flows wired accordingly.
- Implementation: `sop2bpmn/generator.py:9–53`.

### BPMN XML Generation
- Elements are emitted under a single `bpmn:process` with `bpmn:task`, `bpmn:exclusiveGateway`, `bpmn:startEvent`, `bpmn:endEvent`.
- `bpmndi:BPMNDiagram` + `BPMNPlane` include shapes (bounds) and edges (waypoints).
- Implementation: `sop2bpmn/generator.py:56–100`.

### Layout & Edge Routing
- Columnar layout assigns a level to each node using a longest-path-from-start heuristic; vertical spacing prevents stack collisions. Implementation: `sop2bpmn/generator.py:103–145`.
- Orthogonal edge routing docks lines on the right edge of sources and the left edge of targets.
  - Waypoints: horizontal out of source → vertical bend → horizontal into target.
  - Multiple incoming edges are vertically staggered to avoid overlap.
  - Backward/same-column edges take a small detour to avoid bleeding through shapes.
  - Implementation: `sop2bpmn/generator.py:146–155` (helpers) and `sop2bpmn/generator.py:158–199` (routing logic).

### Frontend (React + bpmn-js)
- Viewer: `web/src/App.tsx` uses `bpmn-js/lib/Viewer` to import XML and display the diagram.
  - Import and fit on load: `web/src/App.tsx:7–16`.
  - Zoom tracking and slider control: `web/src/App.tsx:83–86, 200–205`.
  - Fit button inside overlay: `web/src/App.tsx:201–205`.
  - BPMN download: `web/src/App.tsx:151–162`.
- Styling: pastel green canvas with high-contrast edges and labels, scroll/pan/zoom affordances. See `web/src/styles.css`.

### Backend (FastAPI)
- Endpoint `POST /convert` accepts either `text` or `file` form parts and returns `{ bpmn, steps }`.
- File type support: `.docx`, `.txt`, `.pdf` with basic content-type/extension detection.
- Implementation: `server/app.py:21–43` and response building `server/app.py:44–52`.

## Features
- SOP to BPMN 2.0 XML generation with DI.
- Upload `.docx`, `.txt`, `.pdf` or paste text.
- Viewer with zoom in slider, Fit button, panning (hand tool), and green CTA for download.
- Orthogonal edges, edge docking on shape borders, arrowheads at shape contacts, staggered merges.

## Quick Start (Docker)

Prerequisites: Docker + Docker Compose

```bash
docker compose up -d --build
open http://localhost:3000
```

- Nginx proxy serves the UI and proxies API requests to FastAPI.
- Stop with `docker compose down`.

## Local Development

Backend
```bash
cd server
uvicorn server.app:app --reload --port 8000
```

Frontend
```bash
cd web
npm install
npm run dev
# open http://localhost:5173
```

Environment
- Configure API base for the web via `VITE_API_BASE` if not using the proxy, e.g. `VITE_API_BASE=http://localhost:8000`.

Typecheck & Lint
```bash
cd web
npm run typecheck
npm run lint
```

## API
- `POST /convert`
  - Form fields: `text` (string) or `file` (docx/txt/pdf), optional `title`.
  - Response: `{ bpmn: string, steps: Array<{ kind: 'task'|'decision', text, meta? }> }`.

## Known Limitations & Future Work
- Layout is heuristic; complex branching may still create crossings. Next steps: layered graph layout, path channeling, and edge bundling.
- Parser assumes straightforward SOP phrasing; a richer NLP pass can improve decision detection and branch labeling.
- Limited BPMN coverage (only start/end, tasks, exclusive gateways, sequence flows).

## Repository
- Monorepo with `server/` (FastAPI), `sop2bpmn/` (core), `web/` (React), `docker-compose.yml`, and `nginx.conf`.
- Example BPMN output: `examples/example_output.bpmn`.

## Create a Remote Repository & Push
You can keep this public or private. Two non-interactive options are listed below.

Using GitHub CLI (recommended):
```bash
gh auth status # ensure you are logged in
# Public:
gh repo create sop2bpmn --public --source=. --remote=origin --push
# Private:
# gh repo create sop2bpmn --private --source=. --remote=origin --push
```

Using plain git with an existing empty repo:
```bash
git remote add origin https://github.com/<your-user>/sop2bpmn.git
git branch -M main
git push -u origin main
```

## License
Prototype intended for evaluation; add your preferred license if publishing.
