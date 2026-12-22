# Kubernetes Troubleshooting

This directory contains technical incidents encountered while
developing and maintaining the Kubernetes laboratory throughout
the DevOps with Kubernetes course.

Each report documents the observed symptoms, diagnostic procedures,
recovery actions, and lessons learned.

## Debugging Guide

A practical Kubernetes troubleshooting guide covering diagnostic
methodologies, common failure scenarios, command references,
and lessons learned throughout the course.

- [Kubernetes Debugging Guide](debugging-guide.md)

## Incident Index

| ID | Incident | Component | Status |
|---|---|---|---|
| 001 | [K3s agent network initialization failure](001-k3s-agent-network-failure.md) | K3s / Docker / WSL2 | Recovered |
| 002 | [Stale HTTP checks after Ingress migration](002-ingress-health-checks.md) | Bash / Traefik / Service DNS | Resolved |

## Objectives

- Develop systematic troubleshooting skills.
- Understand Kubernetes infrastructure failures.
- Document reproducible diagnostic procedures.
- Improve service recovery and operational practices.
- Maintain a technical knowledge base.
