# Exercise 2.6 — Runtime configuration evidence

[Step 10 guide](../../../the_project/README.md#exercise-26--the-project-step-10) · [Release notes](../../releases/2.6.md)

The local run used ports 9194 and 9195, /tasks and an 80-unit limit. Kubernetes ran both 2.6 images on port 8080 in separate Pods, with /todos and a limit of 140. The local experiment used Python processes. The container inspection and rollout cover the Kubernetes configuration.

The first Docker inspection template expected an ExposedPorts key. Both builds succeeded. The corrected inspection handled the missing optional field and checked both images.

## Configuration

- [Source before](configuration/source-before.txt)

## Application

- [Alternative browser results](application/alternative-browser-results.txt)
- [Alternative runtime](application/alternative-runtime.txt)
- [Backend tests](application/backend-tests.txt)
- [Dynamic character limit](application/dynamic-character-limit.txt)
- [Dynamic image size](application/dynamic-image-size.txt)
- [Runtime configuration tests](application/runtime-configuration-tests.txt)

## Docker

- [Backend build](docker/backend-build.txt)
- [Frontend build](docker/frontend-build.txt)
- [Image inspection template error](docker/image-inspection-template-error.txt)
- [Image inspection](docker/image-inspection.txt)

## Kubernetes

- [Before migration](kubernetes/before-migration.txt)
- [Deployment](kubernetes/deployment.txt)
- [Import and validation](kubernetes/import-and-validation.txt)
- [Runtime environment](kubernetes/runtime-environment.txt)

## Operations

- [Cluster health](operations/cluster-health.txt)

## Screenshots

- [Before migration](../../screenshots/exercise-2.6-before-migration.png)
- [Browser configuration](../../screenshots/exercise-2.6-browser-configuration.png)
- [Dynamic character limit](../../screenshots/exercise-2.6-dynamic-character-limit.png)
- [Image inspection 1](../../screenshots/exercise-2.6-image-inspection_1.png)
- [Image inspection 2](../../screenshots/exercise-2.6-image-inspection_2.png)
- [Runtime environment 1](../../screenshots/exercise-2.6-runtime-environment_1.png)
- [Runtime environment 2](../../screenshots/exercise-2.6-runtime-environment_2.png)
- [Sentinel alternative](../../screenshots/exercise-2.6-sentinel-alternative.png)
- [Sentinel ingress](../../screenshots/exercise-2.6-sentinel-ingress.png)
