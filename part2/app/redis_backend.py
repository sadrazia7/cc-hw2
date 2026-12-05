"""Shared FIFO using atomic Redis list operations."""
from redis import Redis
from redis.backoff import NoBackoff
from redis.exceptions import ConnectionError as RedisConnectionError
from redis.exceptions import TimeoutError as RedisTimeoutError
from redis.retry import Retry

from app.queue import validate


class RedisQueue:
    key = "lab-queue"

    def __init__(self, url):
        self.client = Redis.from_url(
            url, decode_responses=True, socket_connect_timeout=1, socket_timeout=1,
            retry=Retry(NoBackoff(), 0),
        )
        self.observe = None

    def execute(self, operation, *args):
        try:
            if self.observe is None:
                return operation(*args)
            with self.observe(operation.__name__).time():
                return operation(*args)
        except (RedisConnectionError, RedisTimeoutError) as error:
            raise ConnectionError("Redis unavailable") from error

    def join(self, name):
        return self.execute(self.client.rpush, self.key, validate(name))

    def take(self):
        name = self.execute(self.client.lpop, self.key)
        if name is None:
            raise LookupError("empty")
        return name

    def length(self):
        return self.execute(self.client.llen, self.key)
