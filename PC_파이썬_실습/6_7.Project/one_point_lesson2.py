import json
payload = b'{"person_count": 2}'
message = payload.decode("utf-8")
data = json.loads(message)

print(type(payload))    # bytes
print(type(message))    # str
print(type(data))       # dict
print(data["person_count"])