"""The hosted image runs collectstatic with hashed file names (Dockerfile).

That step rejects a CSS or JS file that points to a file which does not exist,
such as a source map left at the end of a vendored library. When it fails,
Render keeps the old version online and the new one never goes live, so the
same step runs here.
"""

import shutil
import tempfile

from django.core.management import call_command
from django.test import SimpleTestCase, override_settings


class HostedStaticBuildTests(SimpleTestCase):
    def test_collectstatic_with_hashed_names_succeeds(self):
        root = tempfile.mkdtemp(prefix="static-build-")
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        storages = {
            "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
            "staticfiles": {
                "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
            },
        }
        with override_settings(STATIC_ROOT=root, STORAGES=storages):
            call_command("collectstatic", interactive=False, verbosity=0)
