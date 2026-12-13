import html, json, os, re, urllib.parse, urllib.request

# Add or remove company board slugs here
GREENHOUSE = ["point72", "singlestore", "degreed", "jumio", "envoyglobalinc",
              "definitivehcindia", "66degrees", "bitgo", "itd"]
LEVER = []

ROLE = re.compile(r"devops|dev ops|cloud|\baws\b|site reliability|\bsre\b|platform engineer|infrastructure|system admin|linux", re.I)
SENIOR = re.compile(r"senior|\bsr\b|staff|principal|\blead\b|manager|architect|director|head of|\b(ii|iii|iv|v)\b", re.I)
INDIA = re.compile(r"india|hyderabad|bengaluru|bangalore|pune|chennai|mumbai|gurgaon|gurugram|noida|^\s*remote\s*$", re.I)
YEARS = re.compile(r"(\d{1,2})\s*\+?\s*(?:(?:-|–|—|to)\s*\d{1,2}\s*)?\+?\s*(?:years?|yrs?)(?=[^.]{0,60}experience)", re.I)

def get(url):
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.load(r)

def send(text):
    data = urllib.parse.urlencode({"chat_id": os.environ["CHAT_ID"], "text": text}).encode()
    urllib.request.urlopen(f"https://api.telegram.org/bot{os.environ['TELEGRAM_TOKEN']}/sendMessage", data, timeout=30)

def jobs(source, slug):
    if source == "greenhouse":
        for j in get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true")["jobs"]:
            yield j["id"], j["title"], j["location"]["name"], j.get("content", ""), j["absolute_url"]
    else:
        for j in get(f"https://api.lever.co/v0/postings/{slug}?mode=json"):
            body = j.get("descriptionPlain", "") + " ".join(l["content"] for l in j.get("lists", []))
            yield j["id"], j["text"], j["categories"].get("location", ""), body, j["hostedUrl"]

try:
    with open("seen.json") as f:
        state = json.load(f)
except FileNotFoundError:
    state = {}

for source, slugs in (("greenhouse", GREENHOUSE), ("lever", LEVER)):
    for slug in slugs:
        key = f"{source}:{slug}"
        first = key not in state
        try:
            seen, matches = set(state.get(key, [])), 0
            for job_id, title, place, body, url in jobs(source, slug):
                if not ROLE.search(title) or SENIOR.search(title) or not INDIA.search(place or ""):
                    continue
                text = re.sub(r"<[^>]*>", " ", html.unescape(body))
                years = [int(n) for n in YEARS.findall(text) if int(n) <= 15]
                if years and max(years) > 1:
                    continue
                matches += 1
                job_id = str(job_id)
                if job_id in seen:
                    continue
                if not first:
                    exp = f"{max(years)}+ yrs" if years else "not stated, check"
                    send(f"{title}\n{slug} | {place}\nExperience: {exp}\n{url}")
                seen.add(job_id)
            if first:
                send(f"Now watching {slug}: {matches} matching jobs already open.")
            state[key] = sorted(seen)
        except Exception as e:
            print(f"{key} failed: {type(e).__name__} {e}")
        finally:
            with open("seen.json", "w") as f:
                json.dump(state, f, indent=1)
