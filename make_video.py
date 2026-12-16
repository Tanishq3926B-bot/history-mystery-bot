"""Make one Hinglish 'what if' Short: script, fact check, dramatic voice, AI pictures, captions."""
import base64, json, os, random, subprocess, sys, time, urllib.error, urllib.request
from PIL import Image, ImageDraw, ImageFont

def secret(name):
    return os.environ.get(name, "").strip() or sys.exit(f"{name} secret is missing.")

GEMINI, CF_TOKEN, CF_ID = secret("GEMINI_API_KEY"), secret("CF_API_TOKEN"), secret("CF_ACCOUNT_ID")
TOPICS = ["the Moon disappeared", "the Earth stopped spinning", "there were no trees",
          "the oceans dried up", "gravity doubled", "the Sun vanished for one day",
          "Earth had rings like Saturn", "humans could breathe underwater", "it rained nonstop for a year",
          "all insects vanished", "Earth had two Suns", "electricity disappeared worldwide"]
FORMAT = """Return only JSON: {"title": "...", "scenes": [{"voice": "...", "caption": "...", "image": "..."}]}
5 scenes, 70 to 80 spoken words in total. Scene 1 is a short shocking hook.
voice: casual Hinglish for a Hindi text-to-speech voice, ALL in Devanagari (English words too).
caption: the same sentence in Roman Hinglish.
image: English description of one picture that shows exactly what this sentence says,
one clear subject in the centre, no text in the picture."""
STYLE = ", dark cinematic digital illustration, dramatic lighting, rich detail, centred subject, no text"

def ask(prompt):
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}],
                       "generationConfig": {"responseMimeType": "application/json"}}).encode()
    for model in ["gemini-3.8-flash", "gemini-3.5-flash-lite"]:
        for attempt in range(3):
            req = urllib.request.Request(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                data=body, headers={"Content-Type": "application/json", "x-goog-api-key": GEMINI})
            try:
                with urllib.request.urlopen(req, timeout=120) as r:
                    parts = json.load(r)["candidates"][0]["content"]["parts"]
                data = json.loads("".join(p.get("text", "") for p in parts))
                if all(s["voice"] and s["caption"] and s["image"] for s in data["scenes"]):
                    return data
            except urllib.error.HTTPError as e:
                print(f"{model}: error {e.code}")
                if e.code not in (429, 500, 503):
                    break
            except Exception as e:
                print(f"{model}: {e}")
            time.sleep(20 * (attempt + 1))
    sys.exit("Gemini did not return a usable script.")

def speak(text, path):
    body = json.dumps({
        "contents": [{"role": "user", "parts": [{"text": text, "speechMetadata": {
            "style": "dramatic suspenseful storyteller, intense opening hook, energetic pace"}}]}],
        "generationConfig": {"responseModalities": ["AUDIO"],
                             "speechConfig": {"voiceConfig": {"voice": "Fenrir"}}}}).encode()
    for model in ["gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts"]:
        for attempt in range(2):
            req = urllib.request.Request(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                data=body, headers={"Content-Type": "application/json", "x-goog-api-key": GEMINI})
            try:
                with urllib.request.urlopen(req, timeout=180) as r:
                    audio = json.load(r)["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]
                with open(path, "wb") as f:
                    f.write(base64.b64decode(audio))
                print(f"Voice made with {model}")
                return
            except urllib.error.HTTPError as e:
                print(f"{model}: error {e.code} {e.read().decode()[:300]}")
                if e.code not in (429, 500, 503):
                    break
            except Exception as e:
                print(f"{model}: {e}")
            time.sleep(30)
    sys.exit("Voice failed. Error 429 means the free limit is used up for now.")

def picture(prompt, path):
    url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ID}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    body = json.dumps({"prompt": (prompt + STYLE)[:2000], "steps": 4}).encode()
    for attempt in range(3):
        req = urllib.request.Request(url, data=body, headers={
            "Authorization": f"Bearer {CF_TOKEN}", "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                image = json.load(r)["result"]["image"]
            with open(path, "wb") as f:
                f.write(base64.b64decode(image))
            return
        except urllib.error.HTTPError as e:
            print(f"Cloudflare error {e.code} {e.read().decode()[:300]}")
        except Exception as e:
            print(f"Cloudflare: {e}")
        time.sleep(15)
    sys.exit("Picture failed. Check CF_API_TOKEN and CF_ACCOUNT_ID.")

def caption(text, path):
    img = Image.new("RGBA", (720, 1280), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=58)
    lines = [""]
    for word in text.split():
        trial = (lines[-1] + " " + word).strip()
        if d.textlength(trial, font=font) <= 620:
            lines[-1] = trial
        else:
            lines.append(word)
    d.multiline_text((360, 900), "\n".join(lines), font=font, fill=(255, 225, 60), anchor="mm",
                     align="center", spacing=14, stroke_width=6, stroke_fill="black")
    img.save(path)

def run(*cmd):
    subprocess.run(cmd, check=True)

def main():
    topic = random.choice(TOPICS)
    draft = ask(f"Write a YouTube Short: What if {topic}? {FORMAT}")
    final = ask("Fact check this script. Fix exaggerated or wrong science, soften uncertain claims, "
                "keep it dramatic.\n" + json.dumps(draft, ensure_ascii=False) + "\n" + FORMAT)
    print(json.dumps(final, ensure_ascii=False, indent=2))
    scenes = final["scenes"]
    speak(" <short pause> ".join(s["voice"] for s in scenes), "voice.wav")
    total = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                           "-of", "csv=p=0", "voice.wav"], text=True))
    letters = sum(len(s["voice"]) for s in scenes)
    names = []
    for i, scene in enumerate(scenes):
        frames = max(30, round(total * len(scene["voice"]) / letters * 30))
        length = frames / 30
        picture(scene["image"], f"{i}.jpg")
        words = scene["caption"].split()
        chunks = [" ".join(words[n:n + 4]) for n in range(0, len(words), 4)]
        inputs = ["-i", f"{i}.jpg"]
        zoom = f"1+0.15*on/{frames}" if i % 2 == 0 else f"1.15-0.15*on/{frames}"
        graph = (f"[0:v]scale=2560:2560,crop=1440:2560,zoompan=z='{zoom}':d={frames}:"
                 "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=720x1280:fps=30,setsar=1[v0]")
        for n, chunk in enumerate(chunks):
            caption(chunk, f"{i}_{n}.png")
            inputs += ["-i", f"{i}_{n}.png"]
            start, end = length * n / len(chunks), length * (n + 1) / len(chunks)
            graph += f";[v{n}][{n + 1}:v]overlay=enable='between(t,{start:.2f},{end:.2f})'[v{n + 1}]"
        run("ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", graph,
            "-map", f"[v{len(chunks)}]", "-frames:v", str(frames),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", f"{i}.mp4")
        names.append(f"file '{i}.mp4'")
    with open("list.txt", "w") as f:
        f.write("\n".join(names))
    run("ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "list.txt",
        "-i", "voice.wav", "-c:v", "copy", "-c:a", "aac", "-ar", "44100", "-shortest", "short.mp4")
    print("Done: short.mp4")

if __name__ == "__main__":
    main()

