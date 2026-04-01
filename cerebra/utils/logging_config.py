from __future__ import annotations

import json
import logging
from datetime import datetime


class JsonChineseFormatter(logging.Formatter):
    """JSON 日志格式器，便于日志平台采集与检索。"""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "时间": datetime.utcnow().isoformat(timespec="milliseconds") + "Z",
            "级别": record.levelname,
            "日志器": record.name,
            "消息": record.getMessage(),
            "文件": record.pathname,
            "行号": record.lineno,
            "函数": record.funcName,
        }
        if record.exc_info:
            payload["异常"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


def setup_logging(level: str = "INFO", fmt: str = "text") -> None:
    """配置全局 logging。

    - level: 日志等级（DEBUG/INFO/WARNING/ERROR）
    - fmt: text 或 json
    """

    root = logging.getLogger()
    root.handlers.clear()

    normalized_level = getattr(logging, str(level).upper(), logging.INFO)
    root.setLevel(normalized_level)

    console = logging.StreamHandler()
    if str(fmt).lower() == "json":
        console.setFormatter(JsonChineseFormatter())
    else:
        console.setFormatter(
            logging.Formatter(
                "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )

    root.addHandler(console)
    logging.getLogger(__name__).info("全局日志初始化完成，日志级别=%s，格式=%s", level, fmt)
