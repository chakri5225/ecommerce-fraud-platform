"""Asks Airbyte to start a sync, if Airbyte is running and its details are in .env.

Otherwise it does nothing, and you start the sync yourself. The next task waits either way.
"""
import json
import os
import sys
import urllib.error
import urllib.request

URL = os.environ["AIRBYTE_URL"].rstrip("/") + "/api/public/v1"
CONNECTION, CLIENT_ID, SECRET = (
    os.environ.get(name, "") for name in ("AIRBYTE_CONNECTION_ID", "AIRBYTE_CLIENT_ID", "AIRBYTE_CLIENT_SECRET"))


def post(path, body, token=None):
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(URL + path, json.dumps(body).encode(), headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


if not (CONNECTION and CLIENT_ID and SECRET):
    print("No Airbyte details in .env. Start the sync yourself in Airbyte.")
    sys.exit()
try:
    token = post("/applications/token", {"client_id": CLIENT_ID, "client_secret": SECRET})["access_token"]
    job = post("/jobs", {"connectionId": CONNECTION, "jobType": "sync"}, token)
    print(f"Airbyte started sync job {job['jobId']}.")
except urllib.error.HTTPError as error:
    if error.code == 409:
        print("Airbyte is already running a sync.")
    else:
        sys.exit(f"Airbyte refused the request: {error.code} {error.read().decode()[:300]}")
except (urllib.error.URLError, TimeoutError):
    print("Airbyte isn't running. Start it, then press Sync now.")
