import json
import re
import shutil
import urllib.parse
import urllib.request
from pathlib import Path

HTML = Path(r"C:\Radyo\index.html")
API = "https://all.api.radio-browser.info/json"
HEADERS = {"User-Agent": "TurkceRadyoGuncelleyici/1.0"}

# Güncellenmesini istediğiniz kanallar (isimler)
WANTED = [
    "Power FM",  "Kral FM",       "Metro FM",        "Power Türk",   "Kral Pop",
    "Süper FM",  "Joy Turk",      "Radyo Karadeniz", "Baba Radyo",   "TRT Radyo",
    "TRT FM",    "Best FM",       "Alem FM",         "Radyo Tatlises",
    "Kalp FM",   "Slow Türk",     "Radyo Alaturka" , "Damar FM",
    "Kiraz FM",  "Radyo Turkuvaz","Radyo Viva",      "Istanbul FM",  "Radyo Fenomen", 
    "Ask Radyo", "Radyo SES",     "Show Radyo",      "Kafa Radyo", 
]


def api_get(path, params):
    url = f"{API}/{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def find_stream(name):
    results = api_get("stations/search", {
        "name": name,
        "countrycode": "TR",
        "hidebroken": "true",
        "order": "clickcount",
        "reverse": "true",
        "limit": 10,
    })
    good = [s for s in results if s.get("lastcheckok") == 1 and s.get("url_resolved")]
    # Sayfa https üzerinden açıldığı için https adresi olanı tercih et
    good.sort(key=lambda s: not s["url_resolved"].startswith("https"))
    return good[0]["url_resolved"] if good else None


def google(name):
    q = urllib.parse.quote_plus(name + " canlı yayın")
    return f"https://www.google.com/search?q={q}"


def js_station(name, url):
    if url:
        return f'    {{ name: {json.dumps(name, ensure_ascii=False)}, url: {json.dumps(url)} }}'
    site = google(name)
    return f'    {{ name: {json.dumps(name, ensure_ascii=False)}, url: "", site: {json.dumps(site)} }}'


def main():
    entries = []
    for name in WANTED:
        try:
            url = find_stream(name)
        except Exception as e:
            print(f"[hata] {name}: {e}")
            url = None
        print(f"{name}: {'bulundu' if url else 'adres bulunamadı'}")
        entries.append(js_station(name, url))

    text = HTML.read_text(encoding="utf-8")
    block = "const stations = [\n" + ",\n".join(entries) + "\n  ];"
    new_text, n = re.subn(r"const stations = \[.*?\];", block, text, flags=re.S)
    if n != 1:
        raise SystemExit("HTML içinde 'const stations' bloğu bulunamadı.")

    shutil.copy(HTML, HTML.with_suffix(".yedek.html"))  # eski sürümün yedeği
    HTML.write_text(new_text, encoding="utf-8")
    print("Tamamlandı:", HTML)


if __name__ == "__main__":
    main()
