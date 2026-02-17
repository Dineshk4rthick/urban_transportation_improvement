# Urban Transport Synchronization Platform (UTSP)

## Overview

UTSP is a real-time multimodal transport coordination platform that synchronizes train/metro arrivals, feeder buses, nearby road traffic, and station crowd levels so that **all modes react together** instead of operating independently.

The system operates at a **single transport hub level**: one railway/metro station + feeder buses + nearby road network.

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        UTSP Architecture                            │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  Data Sources          Event Pipeline       Decision Engine         │
│  ┌──────────┐         ┌──────────────┐     ┌──────────────┐        │
│  │ Train API │────┐   │              │     │ Rule Engine  │        │
│  ├──────────┤    │   │   Redis      │     │ ┌──────────┐ │        │
│  │ Bus GPS   │────┼──▶│   Streams   │────▶│ │Threshold │ │        │
│  ├──────────┤    │   │              │     │ │Evaluator │ │        │
│  │ Crowd Sns │────┤   │   + Pub/Sub │     │ └──────────┘ │        │
│  ├──────────┤    │   └──────────────┘     │ ┌──────────┐ │        │
│  │ Traffic   │────┤                        │ │Constraint│ │        │
│  ├──────────┤    │   Persistence           │ │Solver    │ │        │
│  │ Crowdsrc  │────┘   ┌──────────────┐     │ └──────────┘ │        │
│  └──────────┘         │ PostgreSQL   │     └──────┬───────┘        │
│                       │ + TimescaleDB│            │                 │
│                       └──────────────┘            ▼                 │
│                                          ┌──────────────┐          │
│  Frontends                               │   Actions    │          │
│  ┌──────────────┐                        │ • Hold Bus   │          │
│  │  Operator    │◀──── WebSocket ◀───────│ • Reroute    │          │
│  │  Dashboard   │                        │ • Signal Adj │          │
│  ├──────────────┤                        │ • ETA Update │          │
│  │  Passenger   │◀──── SSE    ◀──────────│ • Advisories │          │
│  │  App         │                        └──────────────┘          │
│  └──────────────┘                                                   │
│                                                                     │
│  Infrastructure: Docker │ Kubernetes │ Prometheus │ Grafana         │
└─────────────────────────────────────────────────────────────────────┘
```

## Technology Stack

| Component | Technology | Justification |
|-----------|-----------|---------------|
| Backend Framework | FastAPI (Python 3.11) | Async-first, OpenAPI generation, production-proven |
| Event Streaming | Redis Streams + Pub/Sub | Low-latency, single-hub scale, simpler ops than Kafka |
| Database | PostgreSQL 15 + TimescaleDB | ACID compliance + time-series for telemetry |
| Cache | Redis 7 | Sub-ms latency, shared with event pipeline |
| Real-time (Operator) | WebSocket | Bidirectional, low-latency operator updates |
| Real-time (Passenger) | Server-Sent Events | Unidirectional, battery-friendly for mobile |
| Auth | JWT + RBAC | Stateless, role-separated access |
| Operator Dashboard | React 18 + TypeScript | Mature ecosystem, rich component libraries |
| Passenger Interface | React 18 + TypeScript | PWA-capable, offline-first potential |
| Mapping | Leaflet + OpenStreetMap | Open source, no vendor lock-in |
| Containerization | Docker + Docker Compose | Standard, reproducible environments |
| Orchestration | Kubernetes (Helm) | Production scaling, self-healing |
| CI/CD | GitHub Actions | Integrated with repo, free tier available |
| Monitoring | Prometheus + Grafana | Industry standard observability |
| Alerting | Alertmanager | Prometheus-native, multi-channel |
| Log Aggregation | Structured JSON logging | Cloud-native, parseable by any aggregator |
| API Gateway | Nginx | Reverse proxy, rate limiting, TLS termination |

## Quick Start

```bash
# Clone and start all services
docker-compose up --build

# Services will be available at:
# API:                http://localhost:8000
# API Docs:           http://localhost:8000/docs
# Operator Dashboard: http://localhost:3000
# Passenger App:      http://localhost:3001
# Grafana:            http://localhost:3002
# Prometheus:         http://localhost:9090
```

## Project Structure

```
utsp/
├── backend/                    # FastAPI backend services
│   ├── app/
│   │   ├── api/v1/endpoints/   # REST API endpoints
│   │   ├── core/               # Config, security, database
│   │   ├── models/             # SQLAlchemy ORM models
│   │   ├── schemas/            # Pydantic request/response schemas
│   │   ├── services/           # Business logic services
│   │   ├── engine/             # Decision engine + rules
│   │   ├── events/             # Event pipeline (Redis Streams)
│   │   ├── crowdsource/        # Crowdsourced reporting layer
│   │   ├── middleware/         # Auth, logging, rate limiting
│   │   ├── simulators/         # Data feed simulators
│   │   └── utils/              # Shared utilities
│   ├── alembic/                # Database migrations
│   └── tests/                  # Unit + integration tests
├── frontend/
│   ├── operator-dashboard/     # React operator UI
│   └── passenger-app/          # React passenger UI
├── infra/
│   ├── docker/                 # Dockerfiles
│   ├── k8s/                    # Kubernetes manifests
│   ├── monitoring/             # Prometheus, Grafana, Alertmanager
│   └── nginx/                  # Reverse proxy config
├── docs/                       # Architecture & API documentation
└── .github/workflows/          # CI/CD pipelines
```

## Roles & Access

| Role | Access |
|------|--------|
| `operator` | Full dashboard, action approval, override capability |
| `supervisor` | Read-only dashboard, audit trail, escalation |
| `passenger` | Passenger app, crowd reports, ETA queries |
| `system` | Internal service-to-service, simulator feeds |

## Decision Engine

The decision engine evaluates multi-source data against configurable thresholds and produces **explainable operational actions**:

1. **Data Aggregation**: Combine train, bus, crowd, traffic feeds into unified hub state
2. **Threshold Evaluation**: Check each dimension against configured thresholds
3. **Rule Matching**: Match hub state against rule library
4. **Constraint Solving**: Ensure actions don't conflict (e.g., don't hold all buses)
5. **Action Generation**: Produce ranked, explained actions with confidence scores
6. **Operator Gate**: High-impact actions require operator approval

## License

Proprietary - Internal Use Only
