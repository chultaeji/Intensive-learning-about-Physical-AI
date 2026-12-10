latest = {"a": None, "b": None}

latest["a"] = {"status": "Normal"}
latest["b"] = {"person_count": 1}

print(latest["a"]["status"])
print(latest["b"]["person_count"])

# 새 데이터가 들어오면 최신값으로 교체
latest["a"] = {"status": "Abnormal"}
latest["b"] = {"person_count": 2}