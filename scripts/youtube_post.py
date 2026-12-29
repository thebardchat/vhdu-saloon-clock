"""Post new @thebardchat YouTube uploads to the VHDU Discord #vhdu-videos channel."""
import json, os, sys, urllib.request, xml.etree.ElementTree as ET

FEED = "https://www.youtube.com/feeds/videos.xml?channel_id=UCFrv2F3Kird13yfBVIflTVA"
SEEN = "youtube_seen.txt"
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}

token = os.environ["TOKEN"]
channel = os.environ["VIDEOS_CHANNEL_ID"]

req = urllib.request.Request(FEED, headers={"User-Agent": "vhdu-saloon-clock"})
root = ET.fromstring(urllib.request.urlopen(req, timeout=30).read())
entries = [(e.find("yt:videoId", NS).text, e.find("a:title", NS).text) for e in root.findall("a:entry", NS)]

seen = set(open(SEEN).read().split()) if os.path.exists(SEEN) else set()
if not seen:  # first run: remember what's already there, post nothing
    open(SEEN, "w").write("\n".join(v for v, _ in entries) + "\n")
    print(f"Seeded {len(entries)} existing videos")
    sys.exit(0)

new = [(v, t) for v, t in entries if v not in seen]
for vid, title in reversed(new):  # oldest first
    body = json.dumps({"content": f"📺 **New VHDU video:** {title}\nhttps://youtu.be/{vid}"}).encode()
    r = urllib.request.Request(
        f"https://discord.com/api/v10/channels/{channel}/messages", data=body, method="POST",
        headers={"Authorization": f"Bot {token}", "Content-Type": "application/json",
                 "User-Agent": "DiscordBot (https://github.com/thebardchat/vhdu-saloon-clock, 1.0)"})
    urllib.request.urlopen(r, timeout=30)
    seen.add(vid)
    print(f"Posted {vid}: {title}")

open(SEEN, "w").write("\n".join(sorted(seen)) + "\n")
print(f"{len(new)} new")
