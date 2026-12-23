"""Generate timestamped records and append them to a shared file."""

import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path


LOG_FILE = Path(os.getenv("LOG_FILE", "/data/output.log"))
INTERVAL_SECONDS = 5

INSTANCE_ID = str(uuid.uuid4())


def current_status():
    timestamp = datetime.now(timezone.utc).isoformat(
        timespec="milliseconds"
    )

    return f"{timestamp.replace('+00:00', 'Z')}: {INSTANCE_ID}"


def main():
    print(f"Log Writer started with UUID {INSTANCE_ID}", flush=True)
    print(f"Writing records to {LOG_FILE}", flush=True)

    try:
        with LOG_FILE.open("a", encoding="utf-8") as log_file:
            while True:
                record = current_status()

                print(record, file=log_file, flush=True)
                print(record, flush=True)

                time.sleep(INTERVAL_SECONDS)

    except KeyboardInterrupt:
        print("Log Writer stopped.", flush=True)


if __name__ == "__main__":
    main()
