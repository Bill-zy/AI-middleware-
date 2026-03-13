"""Performance tests using Locust.

Run with: locust -f tests/performance/locustfile.py --host http://localhost:8000

For headless mode: locust -f tests/performance/locustfile.py --host http://localhost:8000 --headless
For more users: locust -f tests/performance/locustfile.py --host http://localhost:8000 -u 100 -r 10
"""

import random
from locust import HttpUser, task, between, events

# Test configuration
BASE_URL = "http://localhost:8000"


class HealthCheckUser(HttpUser):
    """User that hits the health check endpoint."""

    wait_time = between(0.1, 0.5)  # Short wait for rapid requests
    host = BASE_URL

    @task
    def health_check(self):
        """Hit the health endpoint."""
        self.client.get("/health")

    @task
    def openapi_docs(self):
        """Hit the OpenAPI docs endpoint."""
        self.client.get("/openapi.json")


class ChatUser(HttpUser):
    """User that makes chat completion requests."""

    wait_time = between(1, 3)  # Longer wait for API calls
    host = BASE_URL

    # Sample prompts for testing
    prompts = [
        "Hello, how are you?",
        "What is Python?",
        "Explain machine learning in simple terms.",
        "Write a short poem about technology.",
        "What are the benefits of using FastAPI?",
    ]

    @task
    def chat_completion(self):
        """Make a chat completion request."""
        payload = {
            "messages": [
                {"role": "user", "content": random.choice(self.prompts)}
            ],
            "model": "gpt-4-turbo",
            "max_tokens": 50,
            "temperature": 0.7,
        }

        # Using catch_response to handle expected errors in mock mode
        with self.client.post(
            "/v1/chat",
            json=payload,
            catch_response=True,
        ) as response:
            if response.status_code in [200, 500]:
                # 500 may happen in mock mode without external API
                response.success()
            else:
                response.failure(f"Unexpected status: {response.status_code}")

    @task
    def text_completion(self):
        """Make a text completion request."""
        payload = {
            "prompt": random.choice(self.prompts),
            "model": "gpt-4-turbo",
            "max_tokens": 50,
            "temperature": 0.7,
        }

        with self.client.post(
            "/v1/complete",
            json=payload,
            catch_response=True,
        ) as response:
            if response.status_code in [200, 500]:
                response.success()
            else:
                response.failure(f"Unexpected status: {response.status_code}")


class WorkflowUser(HttpUser):
    """User that makes workflow requests."""

    wait_time = between(2, 5)
    host = BASE_URL

    @task
    def workflow_validate(self):
        """Validate a workflow."""
        payload = {
            "name": "perf-test-workflow",
            "nodes": [
                {
                    "id": "node1",
                    "type": "llm",
                    "provider": "openai",
                    "model": "gpt-4-turbo",
                    "prompt": "Hello",
                }
            ],
            "entry_point": "node1",
        }

        self.client.post("/v1/workflow/validate", json=payload)

    @task
    def workflow_list(self):
        """List workflows."""
        self.client.get("/v1/workflow/list")

    @task
    def workflow_plan(self):
        """Get workflow execution plan."""
        payload = {
            "name": "plan-test",
            "nodes": [
                {
                    "id": "a",
                    "type": "llm",
                    "provider": "openai",
                    "model": "gpt-4-turbo",
                    "prompt": "Task A",
                },
                {
                    "id": "b",
                    "type": "llm",
                    "provider": "openai",
                    "model": "gpt-4-turbo",
                    "prompt": "Task B",
                    "depends_on": ["a"],
                },
            ],
            "entry_point": "a",
        }

        self.client.post("/v1/workflow/plan", json=payload)


class MixedUser(HttpUser):
    """User that mixes different types of requests."""

    wait_time = between(0.5, 2)
    host = BASE_URL

    @task(3)
    def health(self):
        """Health checks are more frequent."""
        self.client.get("/health")

    @task(2)
    def chat(self):
        """Chat requests."""
        payload = {
            "messages": [{"role": "user", "content": "Test"}],
            "model": "gpt-4-turbo",
            "max_tokens": 20,
        }
        self.client.post("/v1/chat", json=payload)

    @task(1)
    def workflow_list(self):
        """Workflow list."""
        self.client.get("/v1/workflow/list")


# Event handlers for custom metrics
@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    """Print test start information."""
    print(f"\n{'='*60}")
    print("Performance Test Starting")
    print(f"Target: {BASE_URL}")
    print(f"{'='*60}\n")


@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    """Print test summary."""
    print(f"\n{'='*60}")
    print("Performance Test Complete")
    print(f"Total requests: {environment.stats.total.num_requests}")
    print(f"Total failures: {environment.stats.total.num_failures}")
    print(f"Avg response time: {environment.stats.total.avg_response_time:.2f}ms")
    print(f"RPS: {environment.stats.total.total_rps:.2f}")
    print(f"{'='*60}\n")


# Custom summary for additional metrics
@events.request.add_listener
def on_request(request_type, name, response_time, response_length, **kwargs):
    """Track request metrics."""
    # This can be extended to collect custom metrics
    pass