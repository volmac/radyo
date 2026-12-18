import json
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

HTML = Path(r"C:\radyo\index.html")
API = "https://all.api.radio-browser.info/json"
HEADERS = {"User-Agent": "RadyoKeyifGuncelleyici/1.0"}
GIT_PUSH = True  # False yaparsanız GitHub'a göndermez, sadece dosyayı günceller

# Bu isimdeki kanallar kontrol edilip gerekirse yenilenir.
# Buradaki olmayan kanallar (elle eklediğiniz özel yayınlar) olduğu gibi korunur.
AUTO = [
    "Power FM", "Metro FM", "Süper FM", "Joy Türk", "Radyo Karadeniz",
    "Baba Radyo", "TRT Radyo", "TRT FM", "Best FM", "Alem FM",
    "Radyo Tatlises", "Kalp FM", "Slow Karadeniz", "Radyo Alaturka", "Damar FM",
    "Kiraz FM", "Radyo Turkuvaz", "Radyo Viva", "Istanbul FM", "Radyo Fenomen",
    "Radyo SES", "Kafa Radyo",
]

PATTERN = re.compile(r'\{\s*name:\s*"([^"]+)",\s*url:\s*"([^"]*)"')


def api_get(path, params):
    url = f"{API}/{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def url_works(url):
    """Yayın adresi çalışıyor mu kontrol eder."""
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=8) as r:
            return r.status == 200 and len(r.read(512)) > 0
    except Exception:
        return False


def find_stream(name):
    """Radio Browser'da Türkiye'deki kanal için çalışan adres arar."""
    try:
        results = api_get("stations/search", {
            "name": name,
            "countrycode": "TR",
            "hidebroken": "true",
            "order": "clickcount",
            "reverse": "true",
            "limit": 10,
        })
    except Exception as e:
        print(f"   arama hatası: {e}")
        return None
    good = [s for s in results if s.get("lastcheckok") == 1 and s.get("url_resolved")]
    good.sort(key=lambda s: not s["url_resolved"].startswith("https"))
    return good[0]["url_resolved"] if good else None


def google(name):
    q = urllib.parse.quote_plus(name + " canlı yayın")
    return f"https://www.google.com/search?q={q}"


def js_station(name, url, custom=False):
    n = json.dumps(name, ensure_ascii=False)
    if url:
        extra = ", custom: true" if custom else ""
        return f"    {{ name: {n}, url: {json.dumps(url)}{extra} }}"
    return f"    {{ name: {n}, url: \"\", site: {json.dumps(google(name))} }}"


def git_yayinla():
    klasor = str(HTML.parent)
    tarih = datetime.now().strftime("%d.%m.%Y %H:%M")
    subprocess.run(["git", "-C", klasor, "add", "index.html"], check=False)
    subprocess.run(["git", "-C", klasor, "commit", "-m", f"kanal listesi guncellendi {tarih}"], check=False)
    subprocess.run(["git", "-C", klasor, "push"], check=False)


def main():
    if not HTML.exists():
        raise SystemExit(f"Dosya bulunamadı: {HTML}")

    text = HTML.read_text(encoding="utf-8")
    current = PATTERN.findall(text)
    if not current:
        raise SystemExit("Kanal listesi dosyada okunamadı.")

    entries = []
    for name, url in current:
        if name in AUTO:
            print(f"{name}: kontrol ediliyor...")
            if url and url_works(url):
                new_url = url
                durum = "çalışıyor"
            else:
                new_url = find_stream(name) or ""
                durum = "yeni adres bulundu" if new_url else "adres bulunamadı, arama bağlantısı kullanılacak"
            print(f"   {durum}")
            entries.append(js_station(name, new_url))
        else:
            print(f"{name}: korundu (elle eklenen)")
            entries.append(js_station(name, url, custom=True))

    block = "const stations = [\n" + ",\n".join(entries) + "\n  ];"
    new_text, n = re.subn(r"const stations = \[.*?\];", block, text, flags=re.S)
    if n != 1:
        raise SystemExit("HTML içinde 'const stations' bloğu bulunamadı.")

    shutil.copy(HTML, HTML.with_name("index.yedek.html"))
    HTML.write_text(new_text, encoding="utf-8")
    print(f"\nTamamlandı. Yedek: {HTML.with_name('index.yedek.html')}")

    if GIT_PUSH:
        git_yayinla()
        print("GitHub'a gönderme denendi. Hata varsa yukarıdaki mesajlara bakın.")


if __name__ == "__main__":
    main()
