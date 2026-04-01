from bilifighter.domain.models import RouteMode
from bilifighter.services.interfaces import RouteDecider


class ThresholdRouteDecider(RouteDecider):
    def __init__(
        self,
        valid_danmaku: int = 0,
        valid_comments: int = 0,
        cold_danmaku_threshold: int = 50,
        cold_comment_threshold: int = 20,
        hot_danmaku_threshold: int = 200,
        hot_comment_threshold: int = 50,
    ) -> None:
        self.valid_danmaku = valid_danmaku
        self.valid_comments = valid_comments
        self.cold_danmaku_threshold = cold_danmaku_threshold
        self.cold_comment_threshold = cold_comment_threshold
        self.hot_danmaku_threshold = hot_danmaku_threshold
        self.hot_comment_threshold = hot_comment_threshold

    def decide(self, video_url: str, requested_mode: RouteMode) -> RouteMode:
        if requested_mode != RouteMode.AUTO:
            return requested_mode
        if (
            self.valid_danmaku < self.cold_danmaku_threshold
            and self.valid_comments < self.cold_comment_threshold
        ):
            return RouteMode.COLD
        if (
            self.valid_danmaku >= self.hot_danmaku_threshold
            or self.valid_comments >= self.hot_comment_threshold
        ):
            return RouteMode.HOT
        return RouteMode.HYBRID
