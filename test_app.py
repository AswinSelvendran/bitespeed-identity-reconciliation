import requests
import time
import json
import sys

# wait for server to start
time.sleep(2)

base_url = "http://localhost:8000"


def test_identify(payload):
    resp = requests.post(f"{base_url}/identify", json=payload)
    print(f"REQUEST: {payload}\nRESPONSE: {json.dumps(resp.json(), indent=2)}\n")
    return resp.json()

print("--- Test 1: New Contact ---")
# If a customer placed an order with email=lorraine@hillvalley.edu & phoneNumber=123456
r1 = test_identify({"email": "lorraine@hillvalley.edu", "phoneNumber": "123456"})
assert r1["contact"]["primaryContatctId"] > 0
assert len(r1["contact"]["emails"]) == 1
assert len(r1["contact"]["phoneNumbers"]) == 1
root_id = r1["contact"]["primaryContatctId"]

print("--- Test 2: Secondary Contact Creation ---")
# and later came back to place another order with email=mcfly@hillvalley.edu & phoneNumber=123456
r2 = test_identify({"email": "mcfly@hillvalley.edu", "phoneNumber": "123456"})
assert r2["contact"]["primaryContatctId"] == root_id
assert "mcfly@hillvalley.edu" in r2["contact"]["emails"]
assert len(r2["contact"]["secondaryContactIds"]) == 1

print("--- Test 3: Returning Same Identity for any fragment ---")
r3 = test_identify({"email": None, "phoneNumber": "123456"})
assert r3["contact"]["primaryContatctId"] == root_id

r4 = test_identify({"email": "lorraine@hillvalley.edu", "phoneNumber": None})
assert r4["contact"]["primaryContatctId"] == root_id

r5 = test_identify({"email": "mcfly@hillvalley.edu", "phoneNumber": None})
assert r5["contact"]["primaryContatctId"] == root_id
assert len(r5["contact"]["secondaryContactIds"]) == 1

print("--- Test 4: Merging two Primary Contacts ---")
# Create another independent primary
r6 = test_identify({"email": "george@hillvalley.edu", "phoneNumber": "919191"})
george_root = r6["contact"]["primaryContatctId"]

r7 = test_identify({"email": "biffsucks@hillvalley.edu", "phoneNumber": "717171"})
biff_root = r7["contact"]["primaryContatctId"]

# Now merge them by sending a request connecting george's email and biff's phone
r8 = test_identify({"email": "george@hillvalley.edu", "phoneNumber": "717171"})
# George's root should become the true primary, Biff's root turning secondary
assert r8["contact"]["primaryContatctId"] == george_root
assert biff_root in r8["contact"]["secondaryContactIds"]
assert "george@hillvalley.edu" in r8["contact"]["emails"]
assert "717171" in r8["contact"]["phoneNumbers"]

print("All tests passed successfully!")
sys.exit(0)
