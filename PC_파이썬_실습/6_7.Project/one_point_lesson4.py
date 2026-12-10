import queue


events = queue.Queue()
events.put( ("a", {"status": "Normal"}) )
events.put( ("b", {"person_count": 2}) )

print( events.get() )
print( events.get() )