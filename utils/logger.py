from contextvars import ContextVar
import json
import logging
import os
import sys

_request_id_var: ContextVar[str] = ContextVar("request_id", default="-")
_user_id_var: ContextVar[str] = ContextVar("user_id", default="-")


def set_log_context(request_id: str | None = None, user_id: int | str | None = None) -> None:
    """Attach request/user correlation identifiers to the active execution context."""
    if request_id is not None:
        _request_id_var.set(str(request_id))
    if user_id is not None:
        _user_id_var.set(str(user_id))


def get_request_id() -> str:
    return _request_id_var.get()


def clear_log_context() -> None:
    _request_id_var.set("-")
    _user_id_var.set("-")


class _ContextFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = _request_id_var.get()
        record.user_id = _user_id_var.get()
        return True


class _JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": self.formatTime(record, datefmt="%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "logger": record.name,
            "request_id": getattr(record, "request_id", "-"),
            "user_id": getattr(record, "user_id", "-"),
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(level: str | None = None, log_format: str | None = None) -> None:
    """Configure root/existing DocMind loggers with consistent level and format."""
    resolved_level = getattr(
        logging,
        (level or os.getenv("LOG_LEVEL", "INFO")).upper(),
        logging.INFO,
    )
    resolved_format = (log_format or os.getenv("LOG_FORMAT", "text")).lower()

    formatter: logging.Formatter
    if resolved_format == "json":
        formatter = _JsonFormatter()
    else:
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - [req=%(request_id)s user=%(user_id)s] - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

    for logger_obj in list(logging.Logger.manager.loggerDict.values()):
        if isinstance(logger_obj, logging.Logger) and logger_obj.handlers:
            logger_obj.setLevel(resolved_level)
            for handler in logger_obj.handlers:
                handler.setLevel(resolved_level)
                handler.setFormatter(formatter)


def get_logger(name: str) -> logging.Logger:
    """Create and return a structured logger carrying request_id and user_id context."""
    logger = logging.getLogger(name)

    if not logger.handlers:
        resolved_level = getattr(
            logging,
            os.getenv("LOG_LEVEL", "INFO").upper(),
            logging.INFO,
        )
        logger.setLevel(resolved_level)
        logger.propagate = False

        ch = logging.StreamHandler(sys.stdout)
        ch.setLevel(resolved_level)
        ch.addFilter(_ContextFilter())

        if os.getenv("LOG_FORMAT", "text").lower() == "json":
            ch.setFormatter(_JsonFormatter())
        else:
            ch.setFormatter(
                logging.Formatter(
                    "%(asctime)s - %(name)s - %(levelname)s - [req=%(request_id)s user=%(user_id)s] - %(message)s",
                    datefmt="%Y-%m-%d %H:%M:%S",
                )
            )

        logger.addHandler(ch)

    return logger
