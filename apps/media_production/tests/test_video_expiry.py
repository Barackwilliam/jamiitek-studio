"""Videos are a test feature: they are deleted after VIDEO_KEEP_HOURS (DEC-037)."""

from datetime import timedelta
from io import StringIO
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from apps.content_packs.models import ContentPack
from apps.media_production.jobs import delete_expired_videos
from apps.media_production.models import VideoRender
from apps.projects.models import Project


@override_settings(VIDEO_KEEP_HOURS=24)
class VideoExpiryTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("owner", password="x-long-pass-1")
        self.project = Project.objects.create(owner=self.user, name="Shop", business_name="Shop")

    def video(self, hours_ago, status=VideoRender.Status.COMPLETED):
        video = VideoRender.objects.create(project=self.project, status=status)
        when = timezone.now() - timedelta(hours=hours_ago)
        VideoRender.objects.filter(pk=video.pk).update(
            created_at=when, finished_at=None if status in VideoRender.ACTIVE_STATUSES else when)
        video.refresh_from_db()
        return video

    def test_old_videos_and_their_files_are_deleted(self):
        old = self.video(25)
        old.file.save("video.mp4", ContentFile(b"x"), save=True)
        name = old.file.name
        storage = old.file.storage
        fresh = self.video(2)
        failed = self.video(30, VideoRender.Status.FAILED)
        pack = ContentPack.objects.create(project=self.project, language="sw", consent=True, video=old)

        self.assertEqual(delete_expired_videos(), 2)

        self.assertFalse(VideoRender.objects.filter(pk__in=[old.pk, failed.pk]).exists())
        self.assertTrue(VideoRender.objects.filter(pk=fresh.pk).exists())
        self.assertFalse(storage.exists(name))
        pack.refresh_from_db()
        self.assertIsNone(pack.video)

    def test_a_video_being_made_is_never_deleted(self):
        running = self.video(30, VideoRender.Status.RUNNING)
        self.assertEqual(delete_expired_videos(), 0)
        self.assertTrue(VideoRender.objects.filter(pk=running.pk).exists())
        self.assertIsNone(running.expires_at)

    def test_expiry_counts_from_the_last_save(self):
        video = self.video(2)
        self.assertAlmostEqual((video.expires_at - video.finished_at).total_seconds(), 24 * 3600)

    def test_worker_deletes_old_videos_when_it_starts(self):
        self.video(25)
        out = StringIO()
        with mock.patch("apps.core.management.commands.run_worker.Command._process_one_round",
                        return_value=(0, False)), mock.patch("time.sleep"):
            call_command("run_worker", "--once", stdout=out)
        self.assertIn("Deleted 1 video", out.getvalue())
        self.assertFalse(VideoRender.objects.exists())

    def test_pages_say_videos_are_a_test(self):
        self.client.force_login(self.user)
        video = self.video(1)
        for url in (reverse("media_production:videos", args=[self.project.pk]),
                    reverse("media_production:studio_new", args=[self.project.pk]),
                    video.get_absolute_url()):
            with self.subTest(url=url):
                page = self.client.get(url).content.decode()
                self.assertIn("Coming soon", page)
        detail = self.client.get(video.get_absolute_url()).content.decode()
        self.assertIn("will be deleted on", detail)
