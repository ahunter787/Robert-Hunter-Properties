"""Host-run preview settings.

The Docker development app stores uploads in the container's /app/media volume.
The 8001 preview runs directly from the worktree on the host, so its media must
live under that worktree instead of the container path. Everything else is the
normal development configuration.
"""

from .development import *  # noqa: F403
from .development import BASE_DIR

MEDIA_ROOT = BASE_DIR / "media"

# The Docker app reaches Mailpit through host.docker.internal. The host-run
# preview reaches the same sink on localhost.
MAILERS["default"]["OPTIONS"]["host"] = "127.0.0.1"
