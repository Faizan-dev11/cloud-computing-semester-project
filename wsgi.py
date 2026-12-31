"""Entry point for Gunicorn and the Flask command line."""

import os

if os.environ.get("APPLICATIONINSIGHTS_CONNECTION_STRING"):
    # Must run before Flask is imported so requests are traced.
    from azure.monitor.opentelemetry import configure_azure_monitor

    configure_azure_monitor(logger_name="app")

from app import create_app  # noqa: E402

app = create_app()
