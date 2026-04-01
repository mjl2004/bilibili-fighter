from __future__ import annotations

from bilifighter.services.interfaces import PublisherClient


class MockPublisherClient(PublisherClient):
    def publish_danmaku(self, video_url: str, text: str, at_sec: int | None) -> None:
        return None

    def publish_comment(self, video_url: str, text: str) -> None:
        return None
