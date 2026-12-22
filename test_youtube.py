import json
import unittest
from unittest.mock import patch

import bablu
import handsfree
import youtube_search as yt


class YoutubeTests(unittest.TestCase):
    def test_word_order(self):
        for words in (
            "Search for Raj Shamani and play first  video in YouTube.",
            "Search on You Tube for Raj Shamani, then play the first video",
            "Could you search for Raj Shamani on YouTube and open the first result?",
            "Open YouTube and search for Raj Shamani and play the first one",
        ):
            self.assertEqual(handsfree.normalize_command(words),
                             "play first youtube video for raj shamani")
        self.assertEqual(handsfree.normalize_command("Search for C++ in YouTube"),
                         "search youtube for c++")
        self.assertIsNone(yt.request("type search for music and play first video on youtube"))
        self.assertIsNone(yt.request("search for how to play first video"))

    @patch("youtube_search.urlopen")
    @patch("actions.open_chrome")
    def test_spoken_request(self, chrome, fetch):
        items = [{"adSlotRenderer": {}}, {"channelRenderer": {}},
                 {"videoRenderer": {"videoId": "bad/link"}},
                 {"videoRenderer": {"videoId": "abc123_X-yZ"}},
                 {"videoRenderer": {"videoId": "secondvideo"}}]
        rows = {"contents": [{"itemSectionRenderer": {"contents": items}}]}
        data = {"contents": {"twoColumnSearchResultsRenderer": {
            "primaryContents": {"sectionListRenderer": rows}}}}
        fetch.return_value.__enter__.return_value.read.return_value = (
            "var ytInitialData = " + json.dumps(data) + ";").encode()
        with patch.multiple(bablu, voice_only=True, scout=None, youtube_request=None), \
             patch("bablu.pet",create=True), patch("bablu.show"), patch("bablu.log"), \
             patch("bablu.worker") as worker:
            bablu.command("search for rajshamani and play first  video in youtube")
            fn, token, topic = worker.call_args.args
            result = fn(token, topic)
            self.assertEqual(fetch.call_args.args[0].full_url,
                             "https://www.youtube.com/results?search_query=rajshamani")
            bablu.dispatch("youtube_result",result)
            chrome.assert_called_once_with("https://www.youtube.com/watch?v=abc123_X-yZ&autoplay=1")
            bablu.command("search for music and play first video in youtube")
            token = bablu.youtube_request
            bablu.command("cancel")
            bablu.dispatch("youtube_result",(token,result[1],result[2]))
            chrome.assert_called_once()

    @patch("youtube_search.urlopen",side_effect=TimeoutError)
    def test_fallback(self, fetch):
        _, url, message = yt.resolve(None, "raj shamani")
        self.assertEqual(url, "https://www.youtube.com/results?search_query=raj+shamani")
        self.assertIn("couldn't", message)
