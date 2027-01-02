# DevOps with Kubernetes

A hands-on Kubernetes laboratory developed throughout the
**DevOps with Kubernetes** course offered by the University of Helsinki.

This repository contains containerized applications, Kubernetes
manifests, architecture documentation, troubleshooting reports,
and practical exercises.

## Application guides

**[Exercise 2.1 — Connecting pods](log_output/README.md#exercise-21--connecting-pods)** · [Ping Pong](ping_pong/README.md#exercise-21--connecting-pods) · [Evidence](docs/evidence/exercise-2.1/) · [Release notes](docs/releases/2.1.md)

**[Exercise 2.2 — The Project, Step 8](the_project/README.md#exercise-22--the-project-step-8)** · [Todo Backend](the_project/todo_backend/README.md) · [Evidence](docs/evidence/exercise-2.2/) · [Release notes](docs/releases/2.2.md)

**[Exercise 2.3 — Keep them separated](log_output/README.md#exercise-23--keep-them-separated)** · [Ping Pong](ping_pong/README.md#exercise-23--keep-them-separated) · [Evidence](docs/evidence/exercise-2.3/) · [Release notes](docs/releases/2.3.md)

**[Exercise 2.4 — The Project, Step 9](the_project/README.md#exercise-24--the-project-step-9)** · [Namespace layout](docs/architecture/namespace-organization.md) · [Evidence](docs/evidence/exercise-2.4/) · [Release notes](docs/releases/2.4.md)

**[Exercise 2.5 — Documentation and ConfigMaps](log_output/README.md#exercise-25--documentation-and-configmaps)** · [ConfigMap](log_output/manifests/configmap.yaml) · [Evidence](docs/evidence/exercise-2.5/) · [Release notes](docs/releases/2.5.md)

**[Exercise 2.6 — The Project, Step 10](the_project/README.md#exercise-26--the-project-step-10)** · [Shared settings](the_project/manifests/configmap.yaml) · [Evidence](docs/evidence/exercise-2.6/) · [Release notes](docs/releases/2.6.md)

**[Exercise 2.7 — Stateful applications](ping_pong/README.md#exercise-27--stateful-applications)** · [PostgreSQL](ping_pong/database/postgres.yaml) · [Evidence](docs/evidence/exercise-2.7/) · [Release notes](docs/releases/2.7.md)

**[Exercise 2.8 — The Project, Step 11](the_project/README.md#exercise-28--the-project-step-11)** · [Todo database](the_project/todo_backend/database/postgres.yaml) · [Evidence](docs/evidence/exercise-2.8/) · [Release notes](docs/releases/2.8.md)

**[Exercise 2.9 — The Project, Step 12](the_project/README.md#exercise-29--the-project-step-12)** · [CronJob](the_project/wiki_job/manifests/cronjob.yaml) · [Evidence](docs/evidence/exercise-2.9/) · [Release notes](docs/releases/2.9.md)

## Objectives

- Understand Kubernetes fundamentals and architecture.
- Build and deploy containerized applications.
- Manage infrastructure through declarative configurations.
- Explore container orchestration and microservices.
- Develop practical DevOps and system administration skills.
- Document technical incidents and recovery procedures.

## Development Environment

| Component | Technology | Version |
|---|---|---|
| Host OS | Windows 11 | — |
| Linux environment | Debian / WSL2 | 13.8 |
| Container engine | Docker Engine | 29.10.1 |
| Docker Compose | Compose Plugin | 5.8.1 |
| Local cluster | k3d | 5.9.0 |
| Kubernetes distribution | K3s | 1.35.5 |
| Kubernetes CLI | kubectl | 1.35.11 |
| Programming language | Python | 3.13 |
| Package manager | uv | 0.13.15 |
| Version control | Git & GitHub | — |

## Repository Structure

| Directory | Description |
|---|---|
| [log_output/](log_output/) | Log Output application and Kubernetes manifests. |
| [ping_pong/](ping_pong/) | HTTP request counter backed by PostgreSQL since exercise 2.7. |
| [infrastructure/storage/](infrastructure/storage/) | Local storage setup and cluster resources. |
| [shared/](shared/) | Historical counter claim for exercise 1.11. |
| [the_project/](the_project/) | Sentinel frontend, image cache and PostgreSQL-backed [Todo Backend](the_project/todo_backend/README.md). |
| [docs/](docs/) | Technical documentation and operational knowledge base. |

## Exercises

<a id="kubernetes-basics"></a>

### 1. Kubernetes basics

| Exercise | Application | Submission |
|---|---|---|
| 1.1 | Log Output | [Exercise 1.1](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/tree/1.1/log_output) |
| 1.2 | The Project, Step 1 | [Exercise 1.2](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/tree/1.2/the_project) |
| 1.3 | Log Output — Declarative Approach | [Exercise 1.3](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/tree/1.3/log_output) |
| 1.4 | The Project, Step 2 | [Exercise 1.4](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/tree/1.4/the_project) |
| 1.5 | The Project, Step 3 | [Exercise 1.5](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/tree/1.5/the_project) |
| 1.6 | The Project, Step 4 | [Exercise 1.6](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/tree/1.6/the_project) |
| 1.7 | Log Output — External Access with Ingress | [Exercise 1.7](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/tree/1.7/log_output) |
| 1.8 | The Project, Step 5 — Ingress | [Exercise 1.8](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/tree/1.8/the_project) |
| 1.9 | Ping Pong and Log Output — Shared Ingress | [Exercise 1.9](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/tree/1.9/ping_pong) |
| 1.10 | Log Output — Even more services | [Exercise 1.10](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/tree/1.10/log_output) |
| 1.11 | Persisting data | [Exercise 1.11](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/tree/1.11) |
| 1.12 | The Project, Step 6 — Persistent image cache | [Exercise 1.12](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/tree/1.12/the_project) |
| 1.13 | The Project, Step 7 | [Exercise 1.13](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/tree/1.13/the_project) |

### 2. Networking between Pods

| Exercise | Application | Submission |
|---|---|---|
| 2.1 | Connecting pods | [Exercise 2.1](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/tree/2.1/log_output) |
| 2.2 | The Project, Step 8 | [Exercise 2.2](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/tree/2.2/the_project) |
| 2.3 | Keep them separated | [Exercise 2.3](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/tree/2.3/log_output) |
| 2.4 | The Project, Step 9 | [Exercise 2.4](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/tree/2.4/the_project) |
| 2.5 | Documentation and ConfigMaps | [Exercise 2.5](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/tree/2.5/log_output) |
| 2.6 | The Project, Step 10 | [Exercise 2.6](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/tree/2.6/the_project) |
| 2.7 | Stateful applications | [Exercise 2.7](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/tree/2.7/ping_pong) |
| 2.8 | The Project, Step 11 | [Exercise 2.8](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/tree/2.8/the_project) |
| 2.9 | The Project, Step 12 | [Exercise 2.9](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/tree/2.9/the_project) |

## Technical Documentation

| Section | Description |
|---|---|
| [Architecture](docs/architecture/) | Infrastructure design, container runtimes, and Kubernetes components. |
| [Storage migration](docs/operations/persistent-volume-migration.md) | Transfer the retained Sentinel volume and verify its contents. |
| [Troubleshooting](docs/troubleshooting/) | Debugging methodology, incident reports, and recovery procedures. |

## Versioning

Each completed exercise is associated with a Git tag and a
corresponding GitHub release.

Exercise links reference the source code at the corresponding
tag, preserving the implementation at each stage of development.

- [GitHub Releases](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/releases)

## Course

[DevOps with Kubernetes — University of Helsinki](https://courses.mooc.fi/org/uh-cs/courses/devops-with-kubernetes-2026)

## Security notes

[Container security and runtime evidence](docs/security/README.md)

## License

See the [LICENSE](LICENSE) file for details.
