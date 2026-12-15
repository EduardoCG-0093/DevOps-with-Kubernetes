import uuid
import time
from datetime import datetime, timezone

random_string = str(uuid.uuid4())

while True:
    timestamp = datetime.now(timezone.utc)
    timestamp = timestamp.isoformat(timespec="milliseconds")
    timestamp = timestamp.replace("+00:00", "Z")

    print(f"{timestamp}: {random_string}", flush=True)

    time.sleep(5)