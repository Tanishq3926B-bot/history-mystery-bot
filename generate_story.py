"""Test step: write one Hinglish what-if script with Gemini."""
import json, os, random, sys, time, urllib.error, urllib.request

KEY = os.environ.get("GEMINI_API_KEY")
if not KEY:
    sys.exit("GEMINI_API_KEY secret is missing.")

MODELS = ["gemini-3.8-flash", "gemini-3.5-flash-lite"]
TOPICS = [
    "What if the Moon disappeared?",
    "What if the Earth stopped spinning?",
    "What if there were no trees?",
    "What if the oceans dried up?",
    "What if gravity doubled?",
    "What if the Sun vanished for one day?",
]
topic = random.choice(TOPICS)
prompt = f"""Topic: {topic}
Write a 45 second YouTube Short script (about 100 words) in casual Hinglish:
everyday Hindi mixed with common English words, all in Roman letters.
Start with a hook question. Use only accepted science and say "shayad" where unsure.
Write only the spoken words."""
body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode()

for model in MODELS:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    for attempt in range(3):
        req = urllib.request.Request(url, data=body, headers={
            "Content-Type": "application/json", "x-goog-api-key": KEY})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                data = json.load(r)
            script = "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
            print(f"Model: {model}\nTopic: {topic}\n\n{script}")
            sys.exit(0)
        except urllib.error.HTTPError as e:
            print(f"{model}: error {e.code} {e.read().decode()[:300]}")
            if e.code not in (429, 500, 503):
                break
        except Exception as e:
            print(f"{model}: {e}")
        time.sleep(20 * (attempt + 1))
sys.exit("No script generated. Send a screenshot of this log.")
