# DevOps with Kubernetes

This repository contains my exercises, applications, Kubernetes manifests, and learning notes for the **DevOps with Kubernetes** course offered by the University of Helsinki.

## Objectives

- Understand Kubernetes fundamentals.
- Build and deploy containerized applications.
- Work with declarative Kubernetes configurations.
- Understand container orchestration and microservices.
- Develop practical DevOps and system administration skills.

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

## Exercises

### Kubernetes Basics

| Exercise | Application | Submission |
|---|---|---|
| 1.1 | Log Output | [Exercise 1.1](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/tree/1.1/log_output) |
| 1.2 | The Project, Step 1 | [Exercise 1.2](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/tree/1.2/the_project) |
| 1.3 | Log Output — Declarative Approach | [Exercise 1.3](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/tree/1.3/log_output) |
| 1.4 | The Project, Step 2 | [Exercise 1.4](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/tree/1.4/the_project) |

## Repository Structure

- `log_output/` — Log Output application and Kubernetes manifests.
- `the_project/` — Todo App, Python source code, dependencies, Dockerfile, and Kubernetes manifests.
- Each exercise is associated with an individual GitHub release.
- Exercise links reference the application source code at its corresponding Git tag.

## Troubleshooting and Incident Reports

Technical incidents encountered during the course, including
infrastructure diagnostics, recovery procedures, and lessons learned.

- [Troubleshooting Knowledge Base](docs/troubleshooting/README.md)

## Course

[DevOps with Kubernetes — University of Helsinki](https://courses.mooc.fi/org/uh-cs/courses/devops-with-kubernetes)

## License

See the [LICENSE](LICENSE) file for details.
