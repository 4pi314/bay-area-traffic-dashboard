from locust import HttpUser, between, task


class TrafficUser(HttpUser):
    wait_time = between(0.2, 1.0)

    @task(4)
    def list_incidents(self):
        with self.client.get("/api/incidents?limit=100", name="/api/incidents", catch_response=True) as response:
            if response.status_code == 200:
                try:
                    data = response.json()
                    if "items" not in data or "snapshot_id" not in data.get("meta", {}):
                        response.failure("Invalid response contract")
                except ValueError:
                    response.failure("Invalid JSON")

    @task(2)
    def filter_incidents(self):
        self.client.get("/api/incidents?road=I-80&severity=unknown", name="/api/incidents (filtered)")

    @task(1)
    def summary(self):
        self.client.get("/api/summary", name="/api/summary")

# Intentionally excludes 511 requests, frontend assets and map tiles.
