"""Make one Hinglish 'what if' Short: script, fact check, dramatic voice, AI pictures, captions."""
import base64, json, os, random, re, subprocess, sys, time, urllib.error, urllib.request
from PIL import Image, ImageDraw, ImageFont

def secret(name):
    return os.environ.get(name, "").strip() or sys.exit(f"{name} secret is missing.")

GEMINI, CF_TOKEN, CF_ID = secret("GEMINI_API_KEY"), secret("CF_API_TOKEN"), secret("CF_ACCOUNT_ID")
TOPICS = ["the Moon disappeared", "the Earth stopped spinning", "there were no trees",
          "the oceans dried up", "gravity doubled", "the Sun vanished for one day",
          "Earth had rings like Saturn", "humans could breathe underwater", "it rained nonstop for a year",
          "all insects vanished", "Earth had two Suns", "electricity disappeared worldwide"]
FORMAT = """Return only JSON: {"title": "...", "scenes": [{"voice": "...", "caption": "...", "images": ["...", "..."]}]}
5 scenes, 70 to 80 spoken words in total. Scene 1 is a short shocking hook.
voice: casual Hinglish for a Hindi text-to-speech voice, ALL in Devanagari (English words too).
caption: the same sentence in Roman Hinglish, with numbers written as digits (42).
Language rule for voice and caption: talk like a young Indian YouTuber. Hindi grammar, but use
English for science words and common nouns (climate, atmosphere, oxygen, temperature, planet).
Never use formal Hindi words like vayumandal, tapmaan, prithvi or vaigyanik.
Say numbers in English: in voice write them as फ़ोर्टी टू, never बयालीस.
images: two different English picture descriptions that show exactly what this sentence says,
each with one clear subject in the centre. If something has disappeared, never mention or show it.
No text, letters, signatures or watermarks."""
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
                if all(s["voice"] and s["caption"] and s["images"] for s in data["scenes"]):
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

HOOK_SPEED = 1.20

def seconds(path):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", path], text=True))

def fast_hook(share):
    """Speed up only the first line: cut at the pause nearest to where it should end."""
    total = seconds("voice.wav")
    log = subprocess.run(["ffmpeg", "-i", "voice.wav", "-af", "silencedetect=noise=-35dB:d=0.15",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    expected = total * share
    pauses = [(a + b) / 2 for a, b in zip(starts, ends) if a > 0.5]
    cut = min(pauses, key=lambda p: abs(p - expected), default=expected)
    if abs(cut - expected) > 2:
        cut = expected
    run("ffmpeg", "-y", "-loglevel", "error", "-i", "voice.wav", "-filter_complex",
        f"[0:a]atrim=0:{cut:.3f},atempo={HOOK_SPEED}[a];"
        f"[0:a]atrim={cut:.3f},asetpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=0:a=1[o]",
        "-map", "[o]", "fast.wav")
    return cut / HOOK_SPEED

def main():
    topic = random.choice(TOPICS)
    draft = ask(f"Write a YouTube Short: What if {topic}? {FORMAT}")
    final = ask("Fact check this script. Fix exaggerated or wrong science, soften uncertain claims, "
                "keep it dramatic. Check every number.\n" + json.dumps(draft, ensure_ascii=False) + "\n" + FORMAT)
    print(json.dumps(final, ensure_ascii=False, indent=2))
    scenes = final["scenes"]
    speak(" <short pause> ".join(s["voice"] for s in scenes), "voice.wav")
    letters = sum(len(x["voice"]) for x in scenes)
    hook = fast_hook(len(scenes[0]["voice"]) / letters)
    rest = seconds("fast.wav") - hook
    other = letters - len(scenes[0]["voice"])
    names, done, clock = [], 0, 0.0
    for i, scene in enumerate(scenes):
        clock += hook if i == 0 else rest * len(scene["voice"]) / other
        total_frames = max(30, round(clock * 30) - done)
        done += total_frames
        words = scene["caption"].split()
        chunks = [" ".join(words[n:n + 4]) for n in range(0, len(words), 4)]
        pictures = scene["images"][:2]
        half = total_frames // len(pictures)
        for k, prompt in enumerate(pictures):
            name = f"{i}_{k}"
            frames = half if k < len(pictures) - 1 else total_frames - half * k
            picture(prompt, f"{name}.jpg")
            inputs = ["-i", f"{name}.jpg"]
            zoom = f"1+0.15*on/{frames}" if (i + k) % 2 == 0 else f"1.15-0.15*on/{frames}"
            graph = (f"[0:v]scale=2560:2560,crop=1440:2560,zoompan=z='{zoom}':d={frames}:"
                     "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=720x1280:fps=30,setsar=1[v0]")
            for n, chunk in enumerate(chunks):
                caption(chunk, f"{name}_{n}.png")
                inputs += ["-i", f"{name}_{n}.png"]
                start = total_frames / 30 * n / len(chunks) - half * k / 30
                end = total_frames / 30 * (n + 1) / len(chunks) - half * k / 30
                graph += f";[v{n}][{n + 1}:v]overlay=enable='between(t,{start:.2f},{end:.2f})'[v{n + 1}]"
            run("ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", graph,
                "-map", f"[v{len(chunks)}]", "-frames:v", str(frames),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", f"{name}.mp4")
            names.append(f"file '{name}.mp4'")
    with open("list.txt", "w") as f:
        f.write("\n".join(names))
    run("ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "list.txt",
        "-i", "fast.wav", "-c:v", "copy", "-c:a", "aac", "-ar", "44100", "-shortest", "short.mp4")
    print("Done: short.mp4")

if __name__ == "__main__":
    main()
