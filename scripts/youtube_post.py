"""Post new @thebardchat YouTube uploads to the VHDU Discord #vhdu-videos channel.

Sources, in order: the channel RSS feed, then the channel's /videos page.
Only videos newer than the newest already-seen one are posted, so a
fallback source that lists older videos never reposts them. If YouTube
can't be reached, the run logs a warning and exits 0 instead of failing.
Add video IDs to youtube_force.txt (one per line) to post them on the next run.
"""
import json, os, re, sys, time, urllib.parse, urllib.request, xml.etree.ElementTree as ET

CHANNEL_ID = "UCFrv2F3Kird13yfBVIflTVA"
FEED = f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL_ID}"
PAGE = "https://www.youtube.com/@thebardchat/videos"
SEEN, FORCE = "youtube_seen.txt", "youtube_force.txt"
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) vhdu-saloon-clock",
      "Accept-Language": "en-US,en;q=0.9"}


def fetch(url, tries=3):
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read()
        except Exception as e:  # 429/503 etc.
            print(f"  {url[:60]}... attempt {i + 1} failed: {e}")
            time.sleep(5 * (i + 1))
    return None


def from_feed():
    raw = fetch(FEED)
    if not raw:
        return None
    root = ET.fromstring(raw)
    return [(e.find("yt:videoId", NS).text, e.find("a:title", NS).text) for e in root.findall("a:entry", NS)]


def from_page():
    raw = fetch(PAGE)
    if not raw:
        return None
    ids = list(dict.fromkeys(re.findall(r'"videoId":"([A-Za-z0-9_-]{11})"', raw.decode("utf-8", "ignore"))))
    return [(v, None) for v in ids[:30]]


def title_of(vid):
    raw = fetch("https://www.youtube.com/oembed?format=json&url=" +
                urllib.parse.quote(f"https://www.youtube.com/watch?v={vid}"))
    return json.loads(raw)["title"] if raw else "New upload"


def post(token, channel, vid, title):
    body = json.dumps({"content": f"📺 **New VHDU video:** {title}\nhttps://youtu.be/{vid}"}).encode()
    r = urllib.request.Request(
        f"https://discord.com/api/v10/channels/{channel}/messages", data=body, method="POST",
        headers={"Authorization": f"Bot {token}", "Content-Type": "application/json",
                 "User-Agent": "DiscordBot (https://github.com/thebardchat/vhdu-saloon-clock, 1.1)"})
    urllib.request.urlopen(r, timeout=30)
    print(f"Posted {vid}: {title}")


def main():
    token, channel = os.environ["TOKEN"], os.environ["VIDEOS_CHANNEL_ID"]
    seen = set(open(SEEN).read().split()) if os.path.exists(SEEN) else set()
    force = [v for v in (open(FORCE).read().split() if os.path.exists(FORCE) else []) if v not in seen]

    entries = from_feed()
    source = "feed"
    if entries is None:
        entries, source = from_page(), "videos page"
    if entries is None and not force:
        print("::warning::YouTube unreachable (feed and videos page); will retry next run")
        return

    new = []
    if entries is not None:
        print(f"Got {len(entries)} videos from {source}")
        if not seen:  # first run: remember what's there, post nothing
            seen.update(v for v, _ in entries)
        else:
            for vid, title in entries:  # newest first; stop at the first one we know
                if vid in seen:
                    break
                new.append((vid, title))
    for vid in force:
        if vid not in [v for v, _ in new]:
            new.append((vid, None))

    for vid, title in reversed(new):  # oldest first
        post(token, channel, vid, title or title_of(vid))
        seen.add(vid)

    open(SEEN, "w").write("\n".join(sorted(seen)) + "\n")
    print(f"{len(new)} posted")


if __name__ == "__main__":
    main()
