# Exercise 2.9 — Hourly reading reminders

- [Offline tests](tests.txt) use simulated Wikipedia and backend responses.
- [Deployment and manual Job](manual-job.txt) cover the live schedule, article selection, POST response and matching task through Ingress.
- [Sentinel screenshot](../../screenshots/exercise-2.9-sentinel.png) shows the reminder in the interface.

The manual Job runs independently of the hourly trigger. Inspect the CronJob's last schedule time after the next hour to check automatic scheduling.

[Project guide](../../../the_project/README.md#exercise-29--the-project-step-12)
