"""Make one Hinglish 'what if' Short: script, fact check, voice, stock clips, captions."""
import json, os, random, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from PIL import Image, ImageDraw, ImageFont

GEMINI = os.environ.get("GEMINI_API_KEY") or sys.exit("GEMINI_API_KEY secret is missing.")
PIXABAY = os.environ.get("PIXABAY_API_KEY") or sys.exit("PIXABAY_API_KEY secret is missing.")
TOPICS = ["the Moon disappeared", "the Earth stopped spinning", "there were no trees",
          "the oceans dried up", "gravity doubled", "the Sun vanished for one day"]
FORMAT = """Return only JSON: {"title": "...", "scenes": [{"voice": "...", "caption": "...", "search": "..."}]}
6 scenes, about 100 spoken words in total.
voice: casual Hinglish for a Hindi text-to-speech voice, ALL in Devanagari (English words too).
caption: the same sentence in Roman Hinglish.
search: 1 to 3 simple English words to find a matching stock video."""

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
                if all(s["voice"] and s["caption"] and s["search"] for s in data["scenes"]):
                    return data
            except urllib.error.HTTPError as e:
                print(f"{model}: error {e.code}")
                if e.code not in (429, 500, 503):
                    break
            except Exception as e:
                print(f"{model}: {e}")
            time.sleep(20 * (attempt + 1))
    sys.exit("Gemini did not return a usable script.")

used = set()
def clip(query, path):
    for q in [query, "earth space"]:
        url = "https://pixabay.com/api/videos/?" + urllib.parse.urlencode(
            {"key": PIXABAY, "q": q[:100], "per_page": 20, "safesearch": "true"})
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            hits = [h for h in json.load(r)["hits"] if h["id"] not in used]
        if hits:
            hit = random.choice(hits[:8])
            used.add(hit["id"])
            req = urllib.request.Request(hit["videos"]["medium"]["url"], headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=180) as r, open(path, "wb") as f:
                f.write(r.read())
            return
    sys.exit(f"No clip found for: {query}")

def caption(text, path):
    img = Image.new("RGBA", (720, 1280), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=46)
    lines = [""]
    for word in text.split():
        trial = (lines[-1] + " " + word).strip()
        if d.textlength(trial, font=font) <= 620:
            lines[-1] = trial
        else:
            lines.append(word)
    d.multiline_text((360, 930), "\n".join(lines), font=font, fill="white", anchor="mm",
                     align="center", spacing=14, stroke_width=5, stroke_fill="black")
    img.save(path)

def run(*cmd):
    subprocess.run(cmd, check=True)

def main():
    topic = random.choice(TOPICS)
    draft = ask(f"Write a YouTube Short: What if {topic}? Start with a hook question. {FORMAT}")
    final = ask("Fact check this script. Fix exaggerated or wrong science, soften uncertain claims, "
                "keep it lively.\n" + json.dumps(draft, ensure_ascii=False) + "\n" + FORMAT)
    print(json.dumps(final, ensure_ascii=False, indent=2))
    names = []
    for i, scene in enumerate(final["scenes"]):
        run("edge-tts", "--voice", "hi-IN-MadhurNeural", "--rate=+8%",
            "--text", scene["voice"], "--write-media", f"{i}.mp3")
        clip(scene["search"], f"{i}.src.mp4")
        caption(scene["caption"], f"{i}.png")
        length = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", f"{i}.mp3"], text=True).strip()
        run("ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "-1", "-i", f"{i}.src.mp4",
            "-i", f"{i}.png", "-i", f"{i}.mp3", "-filter_complex",
            "[0:v]scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,setsar=1,fps=30[b];"
            "[b][1:v]overlay[v]", "-map", "[v]", "-map", "2:a", "-t", length,
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "44100", f"{i}.mp4")
        names.append(f"file '{i}.mp4'")
    with open("list.txt", "w") as f:
        f.write("\n".join(names))
    run("ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "list.txt",
        "-c", "copy", "short.mp4")
    print("Done: short.mp4")

if __name__ == "__main__":
    main()
