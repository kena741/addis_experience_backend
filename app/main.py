import os
import sys

from app.api import create_app

try:
    app = create_app()
    port = int(os.getenv("PORT", "8000"))
except (ValueError, TypeError, KeyError, ImportError, AttributeError, OSError) as e:
    print(f"Error starting server: {e}")
    sys.exit(1)
