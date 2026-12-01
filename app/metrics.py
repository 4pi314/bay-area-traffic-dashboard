import time
from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram, ProcessCollector


class Metrics:
    def __init__(self):
        self.registry = CollectorRegistry()
        ProcessCollector(registry=self.registry)
        self.requests = Counter("traffic_http_requests_total", "Completed HTTP requests", ["method", "route", "status"], registry=self.registry)
        self.latency = Histogram("traffic_http_request_seconds", "HTTP latency", ["method", "route"], registry=self.registry)
        self.data_age = Gauge("traffic_snapshot_age_seconds", "Age of the last observed snapshot; -1 before any snapshot read", registry=self.registry)
        self.fetched_at = None
        self.budget = Gauge("traffic_provider_attempts_last_hour", "Shared collector outbound attempts in the rolling hour", registry=self.registry)
        self.collection_success = Gauge("traffic_last_collection_success", "Whether latest collector outcome was success", registry=self.registry)
        self.storage_up = Gauge("traffic_storage_up", "Whether the last metrics DB check succeeded", registry=self.registry)
        self.data_age.set_function(lambda: max(0, time.time()-self.fetched_at) if self.fetched_at is not None else -1)
