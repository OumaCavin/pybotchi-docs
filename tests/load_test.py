# =============================================================================
# PyBotchi - Load Testing Configuration
# Author: Cavin Otieno
# Usage: locust -f tests/load_test.py --host=http://localhost:8000
# =============================================================================

import os
import random
import time
from locust import HttpUser, task, between, events
from locust.runners import MasterRunner
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# =============================================================================
# Configuration
# =============================================================================

BASE_URL = os.getenv("LOCUST_HOST", "http://localhost:8000")
API_KEY = os.getenv("TEST_API_KEY", "")


# =============================================================================
# Helper Functions
# =============================================================================

def get_auth_headers(token):
    """Get authorization headers with JWT token."""
    return {"Authorization": f"Bearer {token}"}


def create_session_and_get_token(client):
    """Create a session and return the token."""
    response = client.post(f"{BASE_URL}/session")
    if response.status_code == 200:
        return response.json().get("token")
    return None


# =============================================================================
# Load Test User - Basic User Behavior
# =============================================================================

class PyBotchiUser(HttpUser):
    """
    Simulates a basic user interacting with PyBotchi API.
    Tests common user scenarios under load.
    """

    # Wait between 1-5 seconds between tasks
    wait_time = between(1, 5)

    # Store token for this user
    token = None

    def on_start(self):
        """Called when a user starts. Create a session."""
        self.token = create_session_and_get_token(self.client)
        if self.token:
            logger.info(f"User started with session token")

    def on_stop(self):
        """Called when a user stops. Clean up if needed."""
        if self.token:
            # Could delete session here
            pass

    @task(10)
    def health_check(self):
        """Check health endpoint (high priority)."""
        self.client.get(f"{BASE_URL}/health", name="/health")

    @task(5)
    def get_analytics(self):
        """Get global analytics."""
        self.client.get(f"{BASE_URL}/analytics/global", name="/analytics/global")

    @task(3)
    def create_session(self):
        """Create a new session."""
        self.client.post(f"{BASE_URL}/session", name="/session")

    @task(2)
    def get_cache_stats(self):
        """Get cache statistics."""
        self.client.get(f"{BASE_URL}/cache/stats", name="/cache/stats")

    @task(1)
    def send_message(self):
        """Send a chat message to an existing session."""
        if not self.token:
            self.token = create_session_and_get_token(self.client)

        if self.token:
            messages = [
                "Hello, how are you?",
                "What is Python?",
                "Explain machine learning",
                "What can you do?",
                "Tell me about Azure OpenAI"
            ]

            self.client.post(
                f"{BASE_URL}/session/test_session/message",
                headers=get_auth_headers(self.token),
                json={"content": random.choice(messages)},
                name="/session/message"
            )


# =============================================================================
# Load Test User - Heavy User Behavior
# =============================================================================

class PyBotchiHeavyUser(HttpUser):
    """
    Simulates a heavy user making many requests.
    Tests system under stress.
    """

    wait_time = between(0.1, 0.5)  # Fast requests
    token = None

    def on_start(self):
        """Create session on start."""
        self.token = create_session_and_get_token(self.client)

    @task(20)
    def rapid_health_checks(self):
        """Make rapid health check requests."""
        self.client.get(f"{BASE_URL}/health", name="/health [heavy]")

    @task(10)
    def rapid_analytics(self):
        """Make rapid analytics requests."""
        self.client.get(f"{BASE_URL}/analytics/global", name="/analytics/global [heavy]")

    @task(5)
    def check_cache(self):
        """Check cache statistics."""
        self.client.get(f"{BASE_URL}/cache/stats", name="/cache/stats [heavy]")


# =============================================================================
# Load Test User - File Upload User
# =============================================================================

class PyBotchiFileUploader(HttpUser):
    """
    Simulates a user uploading files.
    Tests file processing under load.
    """

    wait_time = between(2, 10)
    token = None

    def on_start(self):
        """Create session on start."""
        self.token = create_session_and_get_token(self.client)

    @task(3)
    def upload_small_pdf(self):
        """Upload a small PDF file."""
        if not self.token:
            return

        # Simulate PDF content
        pdf_content = b"%PDF-1.4\n1 0 obj\n<<\n/Type /Catalog\n>>\nendobj\n"

        files = {
            "file": ("test.pdf", pdf_content, "application/pdf")
        }

        self.client.post(
            f"{BASE_URL}/upload-file",
            headers=get_auth_headers(self.token),
            files=files,
            name="/upload-file [small pdf]"
        )

    @task(2)
    def upload_text_file(self):
        """Upload a text file."""
        if not self.token:
            return

        text_content = b"This is a test document.\n" * 100

        files = {
            "file": ("test.txt", text_content, "text/plain")
        }

        self.client.post(
            f"{BASE_URL}/upload-file",
            headers=get_auth_headers(self.token),
            files=files,
            name="/upload-file [text]"
        )

    @task(1)
    def upload_csv(self):
        """Upload a CSV file."""
        if not self.token:
            return

        csv_content = b"name,value\nitem1,100\nitem2,200\nitem3,300\n"

        files = {
            "file": ("test.csv", csv_content, "text/csv")
        }

        self.client.post(
            f"{BASE_URL}/upload-file",
            headers=get_auth_headers(self.token),
            files=files,
            name="/upload-file [csv]"
        )


# =============================================================================
# Load Test User - Search User
# =============================================================================

class PyBotchiSearchUser(HttpUser):
    """
    Simulates a user performing searches.
    Tests search functionality under load.
    """

    wait_time = between(1, 3)
    token = None

    def on_start(self):
        """Create session on start."""
        self.token = create_session_and_get_token(self.client)

    @task(5)
    def search_simple(self):
        """Perform a simple search."""
        if not self.token:
            return

        queries = ["python", "machine learning", "azure", "api", "test"]

        self.client.get(
            f"{BASE_URL}/search?query={random.choice(queries)}",
            headers=get_auth_headers(self.token),
            name="/search"
        )

    @task(3)
    def search_with_special_chars(self):
        """Search with special characters."""
        if not self.token:
            return

        queries = ["python api", "machine learning", "test query", "data science"]

        self.client.get(
            f"{BASE_URL}/search?query={random.choice(queries)}",
            headers=get_auth_headers(self.token),
            name="/search [special]"
        )

    @task(2)
    def index_session(self):
        """Index a session for search."""
        if not self.token:
            return

        self.client.post(
            f"{BASE_URL}/search/index-session?session_id=test_session",
            headers=get_auth_headers(self.token),
            name="/search/index"
        )


# =============================================================================
# Load Test User - Export User
# =============================================================================

class PyBotchiExportUser(HttpUser):
    """
    Simulates a user exporting conversations.
    Tests export functionality under load.
    """

    wait_time = between(2, 5)
    token = None

    def on_start(self):
        """Create session on start."""
        self.token = create_session_and_get_token(self.client)

    @task(3)
    def export_markdown(self):
        """Export conversation as Markdown."""
        if not self.token:
            return

        self.client.get(
            f"{BASE_URL}/session/test_session/export?format=markdown",
            headers=get_auth_headers(self.token),
            name="/export [markdown]"
        )

    @task(2)
    def export_json(self):
        """Export conversation as JSON."""
        if not self.token:
            return

        self.client.get(
            f"{BASE_URL}/session/test_session/export?format=json",
            headers=get_auth_headers(self.token),
            name="/export [json]"
        )


# =============================================================================
# Event Handlers
# =============================================================================

@events.request.add_listener
def on_request(request_type, name, response_time, response_length, exception, **kwargs):
    """Log requests for monitoring."""
    if exception:
        logger.error(f"Request failed: {name} - {exception}")
    elif response_time > 1000:
        logger.warning(f"Slow request: {name} - {response_time}ms")


@events.spawning_complete.add_listener
def on_spawning_complete(user_count, **kwargs):
    """Log when spawning is complete."""
    logger.info(f"Spawning complete. Total users: {user_count}")


@events.quitting.add_listener
def on_quitting(environment, **kwargs):
    """Log statistics on quit."""
    if environment.stats.total.fail_ratio > 0.1:
        logger.error(f"High failure rate: {environment.stats.total.fail_ratio * 100:.2f}%")
    else:
        logger.info(f"Tests completed. Total requests: {environment.stats.total.num_requests}")
        logger.info(f"Average response time: {environment.stats.total.avg_response_time:.2f}ms")


# =============================================================================
# Main Entry Point
# =============================================================================

if __name__ == "__main__":
    import os
    import sys

    # Default to running against localhost
    host = os.getenv("LOCUST_HOST", "http://localhost:8000")

    print(f"""
    ========================================
    PyBotchi Load Testing
    ========================================

    Target: {host}

    Run with:
        locust -f tests/load_test.py --host={host}

    With headless mode:
        locust -f tests/load_test.py --host={host} --headless -u 100 -r 10 -t 60s

    With specific user classes:
        locust -f tests/load_test.py --host={host} --headless -u 50 -r 5 -t 120s
    """)
