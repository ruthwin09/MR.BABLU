"""Explicit YouTube searches and first-video requests."""
import json
import re
from urllib.parse import quote_plus
from urllib.request import Request, urlopen


def request(text):
    """Return (topic, play_first) only for explicit YouTube commands."""
    text = " ".join(text.split())
    text = re.sub(r"^open (?:the )?you ?tube(?: app)?[, ]+(?:and )?search ", "search youtube ", text)
    prefix = re.match(r"^(?:search|look up|find) (?:for )?(?:(?:on |in )?you ?tube (?:for )?)?", text)
    if not prefix:
        return None
    body = text[prefix.end():]
    explicit = bool(re.search(r"\byou ?tube\b", prefix[0]))
    # YouTube can appear before the topic, after it, or after the playback step.
    def strip_site(value):
        nonlocal explicit
        site = re.search(r" (?:on|in) you ?tube(?: app)?$", value)
        if site:
            explicit = True
            return value[:site.start()]
        return value

    body = strip_site(body.rstrip(" ,.!?"))
    play = re.search(r"[, .]+(?:and )?(?:then )?(?:play|open) (?:the )?(?:first|1st) (?:video|result|one)(?: please)?$", body)
    if play:
        body = strip_site(body[:play.start()].rstrip(" ,.!?"))
    if explicit and body:
        return body, bool(play)


def first_video(page):
    """Only accept organic video rows, never arbitrary links, ads or shelves."""
    marker = re.search(r'(?:var\s+ytInitialData|window\["ytInitialData"\]|ytInitialData)\s*=\s*', page)
    if not marker:
        return None
    data, _ = json.JSONDecoder().raw_decode(page, marker.end())
    sections = data["contents"]["twoColumnSearchResultsRenderer"]["primaryContents"]["sectionListRenderer"]["contents"]
    for section in sections:
        for item in section.get("itemSectionRenderer", {}).get("contents", []):
            video = item.get("videoRenderer", {})
            video_id = video.get("videoId")
            if (isinstance(video_id, str) and re.fullmatch(r"[\w-]{11}", video_id, re.ASCII)
                    and video.get("isPlayable") is not False and not video.get("upcomingEventData")):
                return video_id


def resolve(token, topic):
    search = "https://www.youtube.com/results?search_query=" + quote_plus(topic)
    try:
        req = Request(search, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"})
        with urlopen(req, timeout=7) as response:
            video = first_video(response.read(6000000).decode("utf-8", "replace"))
        if video:
            return token, "https://www.youtube.com/watch?v=" + video + "&autoplay=1", "Opening the first video for " + topic
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
        pass
    return token, search, "I couldn't identify the first video. Showing YouTube results for " + topic

