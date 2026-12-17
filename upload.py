"""Make one Short with make_video.py and upload it to YouTube."""
import json, os, sys, urllib.error, urllib.parse, urllib.request
import make_video

def secret(name):
    try:
        return json.loads(os.environ[name])
    except Exception:
        sys.exit(f"{name} secret is missing or is not the complete JSON text.")

def call(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return r.headers, r.read()
    except urllib.error.HTTPError as e:
        sys.exit(f"YouTube/Google error {e.code}: {e.read().decode()[:600]}")

app, token = secret("YT_CLIENT_SECRET")["installed"], secret("YT_TOKEN")
body = urllib.parse.urlencode({"client_id": app["client_id"], "client_secret": app["client_secret"],
                               "refresh_token": token["refresh_token"],
                               "grant_type": "refresh_token"}).encode()
auth = {"Authorization": "Bearer " + json.loads(call("https://oauth2.googleapis.com/token", body)[1])["access_token"]}
api = "https://www.googleapis.com/youtube/v3/"

# Titles already on the channel, so topics are not repeated
channel = json.loads(call(api + "channels?part=snippet,contentDetails&mine=true", headers=auth)[1])["items"][0]
print("Channel:", channel["snippet"]["title"])
if "final scenario" not in channel["snippet"]["title"].lower():
    sys.exit("Wrong channel. Nothing was uploaded.")
playlist = channel["contentDetails"]["relatedPlaylists"]["uploads"]
used = []
try:
    url = api + f"playlistItems?part=snippet&maxResults=50&playlistId={playlist}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=auth), timeout=60) as r:
        used = [i["snippet"]["title"] for i in json.load(r)["items"]]
except urllib.error.HTTPError:
    pass  # a channel with no uploads yet can return 404

last, original = {}, make_video.ask
def ask(prompt):
    if prompt.startswith("Write a YouTube Short"):
        prompt = ("Write a YouTube Short about a science 'What if' question of your choice. "
                  f"Do not repeat any of these topics: {json.dumps(used, ensure_ascii=False)}. "
                  "title: short catchy Roman Hinglish. " + make_video.FORMAT)
    last.update(original(prompt))
    return last
make_video.ask = ask
make_video.main()

privacy = os.environ.get("PRIVACY") or "public"
title = last["title"].replace("<", "").replace(">", "")[:90]
text = " ".join(s["caption"] for s in last["scenes"]).replace("<", "").replace(">", "")
meta = {"snippet": {"title": title, "categoryId": "27",
                    "description": text + "\n\nAI voice and AI pictures.\n#Shorts #WhatIf #Science"},
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False,
                   "containsSyntheticMedia": True}}
with open("short.mp4", "rb") as f:
    video = f.read()
headers, _ = call("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                  json.dumps(meta).encode(),
                  {**auth, "Content-Type": "application/json", "X-Upload-Content-Type": "video/mp4",
                   "X-Upload-Content-Length": str(len(video))})
result = json.loads(call(headers["Location"], video, {**auth, "Content-Type": "video/mp4"})[1])
print(f"Uploaded: https://youtube.com/shorts/{result['id']}")
print("Visibility:", result["status"]["privacyStatus"])
