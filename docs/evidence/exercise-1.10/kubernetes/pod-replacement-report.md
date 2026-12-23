# Exercise 1.10 — Pod replacement and emptyDir

The replacement Pod served a fresh log through the existing Service. The last successful HTTP response from the original Pod contained 659 records and two Writer UUIDs. The first successful response after replacement contained one record and a new UUID. Neither previous UUID appeared in the new file.

## Identity and storage

| Observation | Original | Replacement |
| --- | --- | --- |
| Pod | log-output-699fb98d46-48242 | log-output-699fb98d46-kf24p |
| Pod UID | 2afd0c83-9f1d-4ab2-a449-210e077e3c8a | 1830e287-3468-45ab-aeb9-801825970710 |
| Node | k3d-dwk-server-0 | k3d-dwk-agent-0 |
| Pod IP | 10.42.0.18 | 10.42.2.15 |
| Device and inode | 2096 / 201302 | 2096 / 201335 |
| File snapshot records | 607 | 21 |
| Service ClusterIP | 10.43.193.250 | 10.43.193.250 |
| Deployment revision | 3 | 3 |

The Service retained UID `36c4f259-3029-4861-b7dd-1c7594784b8e`. The Pod UID embedded in each emptyDir mount path changed. The old volume survived the individual Reader and Writer restarts in experiments 12A and 12B. The replacement Pod received its own volume.

File snapshots and HTTP samples were collected at different times. The Writer appended records every five seconds. The original file snapshot preceded monitoring and the replacement snapshot followed it.

## Timeline

All times are UTC on 2026-12-23. The table uses the end of each observation. HTTP and Kubernetes polling ran independently. These times include sampling and query latency.

| Time | Observation |
| --- | --- |
| 06:24:20.764 | Client recorded the deletion request before invoking kubectl. |
| 06:24:21.116 | Last HTTP 200 from the original log, 659 records. |
| 06:24:21.364 | First HTTP 503. |
| 06:24:21.612 | Old endpoint had ready=false, serving=true, terminating=true. No ready endpoint was observed in this sample. |
| 06:24:21.709 | Old Pod still reported Ready while deletion was in progress. |
| 06:24:22.373 | New Pod observed alongside the old Pod, initially unready. |
| 06:24:23.615 | Last HTTP 503. |
| 06:24:23.867 | HTTP 200 with one record from the new Writer. |
| 06:24:23.972 | New endpoint ready, old endpoint still terminating. |
| 06:24:51.797 | Only the new endpoint remained. |
| 06:24:52.504 | Only the new Pod remained. |

## Availability

The monitor collected 480 HTTP requests, 224 Pod snapshots and 224 EndpointSlice snapshots. There were 470 HTTP 200 responses (97.92%) and 10 consecutive HTTP 503 responses (2.08%). Mean latency for HTTP 200 was 4.335 ms.

The interval from the first observed 503 to the first subsequent 200 was 2.503 seconds. The exact outage boundaries fall between samples. The interruption coincided with the loss of the only ready endpoint. The monitor did not capture the component that generated each 503.

The new Writer UUID was `dc80c1ed-5e1d-4327-a878-0531f5f8b5c2`. By the end of monitoring its log had grown to 17 records.

## Captured data

- [HTTP samples](replacement-monitor/http.csv)
- [Pod snapshots](replacement-monitor/pods.jsonl)
- [EndpointSlice snapshots](replacement-monitor/endpointslices.jsonl)
