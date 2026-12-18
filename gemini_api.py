import json
import time
import urllib.error
import urllib.request

RETRYABLE_STATUS_CODES={429,500,502,503,504}
MAX_ATTEMPTS=3

def request_json(request,timeout):
 for attempt in range(MAX_ATTEMPTS):
  try:
   with urllib.request.urlopen(request,timeout=timeout) as response:
    body=response.read().decode('utf-8')
   try:
    return json.loads(body)
   except json.JSONDecodeError:
    if attempt==MAX_ATTEMPTS-1:
     raise
    time.sleep(2**(attempt+1))
  except urllib.error.HTTPError as exc:
   if exc.code not in RETRYABLE_STATUS_CODES or attempt==MAX_ATTEMPTS-1:
    raise
   retry_after=exc.headers.get('Retry-After') if exc.headers else None
   try:
    delay=min(max(float(retry_after),0),10)
   except (TypeError,ValueError):
    delay=2**(attempt+1)
   exc.close()
   time.sleep(delay)
