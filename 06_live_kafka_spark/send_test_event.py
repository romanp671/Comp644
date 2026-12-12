"""Send one clearly labeled TEST event to the live HTTP-to-Kafka producer."""
import json
from urllib.request import Request, urlopen

url = "http://127.0.0.1:8765/collision"
payload = {
    "collision_type": "Rear end",
    "weather": "Clear",
    "lighting": "Daylight",
    "road_condition": "Dry",
    "number_injured": 1,
    "number_killed": 0,
    "source": "TEST_EVENT_NOT_REAL_COLLISION"
}
req = Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
with urlopen(req, timeout=20) as response:
    print(response.read().decode("utf-8"))
print("This was a test event, NOT a real reported collision.")
