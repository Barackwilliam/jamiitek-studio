import functools
import io
import shutil
import tempfile
import threading
import zipfile
from datetime import timedelta
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from apps.content_packs.models import ContentPack
from apps.content_packs.pipeline import (
    PackAlreadyRunning,
    claim_next_pack,
    fail_stale_packs,
    run_pack_step,
    start_pack,
)
from apps.creative_assets.importing import claim_next_import, run_import
from apps.creative_assets.tests.helpers import image_bytes
from apps.media_production.jobs import claim_next_render, run_render
from apps.media_production.tests.helpers import requires_ffmpeg, tiny_profiles
from apps.projects.models import Project
from apps.website_analyzer.crawler import crawl
from apps.website_analyzer.fetch import safe_fetch
from apps.website_analyzer.jobs import claim_next_analysis, run_analysis

FIXTURES = Path(__file__).resolve().parents[2] / "website_analyzer" / "tests" / "fixtures" / "site"


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class PackTestCase(TestCase):
    def setUp(self):
        self.media_root = tempfile.mkdtemp()
        media = override_settings(MEDIA_ROOT=self.media_root)
        media.enable()
        self.addCleanup(media.disable)
        self.addCleanup(shutil.rmtree, self.media_root, ignore_errors=True)
        self.user = get_user_model().objects.create_user("neema", password="x-long-pass-1")


@override_settings(AI_TEXT_API_KEY="", AI_TEXT_BASE_URL="")
class FullPackTests(PackTestCase):
    """The fixture website becomes posters, posts and a video with no AI and no clicks."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.site = tempfile.mkdtemp()
        shutil.copytree(FIXTURES, cls.site, dirs_exist_ok=True)
        Path(cls.site, "images").mkdir(exist_ok=True)
        Path(cls.site, "images", "pilau.jpg").write_bytes(image_bytes(size=(900, 700)))
        handler = functools.partial(QuietHandler, directory=cls.site)
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        shutil.rmtree(cls.site, ignore_errors=True)
        super().tearDownClass()

    def run_worker(self, pack, rounds=60):
        fetch = functools.partial(safe_fetch, resolver=lambda host, port: ["127.0.0.1"],
                                  is_allowed_ip=lambda ip: ip == "127.0.0.1", allowed_ports={self.port})
        for _ in range(rounds):
            analysis = claim_next_analysis()
            if analysis:
                run_analysis(analysis, crawl_function=functools.partial(crawl, fetch=fetch, min_delay=0))
            job = claim_next_import()
            if job:
                run_import(job, fetch=fetch, sleep=lambda s: None, delay=0)
            render = claim_next_render()
            if render:
                with tiny_profiles():
                    run_render(render)
            ContentPack.objects.filter(pk=pack.pk).update(next_check_at=timezone.now())
            claimed = claim_next_pack()
            if claimed:
                claimed = run_pack_step(claimed)
                if not claimed.is_active:
                    break
        pack.refresh_from_db()
        return pack

    @requires_ffmpeg
    def test_website_to_finished_pack(self):
        project = Project.objects.create(owner=self.user, name="Mama Neema",
                                         website_url=f"http://mamaneema.test:{self.port}/index.html")
        pack = self.run_worker(start_pack(project, "sw", consent=True))

        self.assertEqual(pack.status, ContentPack.Status.COMPLETED, pack.error_message)
        self.assertEqual(pack.stage, ContentPack.Stage.DONE)
        self.assertEqual(pack.posters.count(), 3)
        self.assertEqual(len(pack.captions), 3)
        self.assertFalse(pack.used_ai)
        self.assertTrue(any("not switched on" in note for note in pack.notes))
        self.assertTrue(project.assets.filter(rights_confirmed=True).exists())
        self.assertEqual(pack.video.status, "completed")
        self.assertIn("Mama Neema Catering", pack.captions[0]["text"])
        self.assertTrue(all(p.background_id for p in pack.posters.all()))

        self.client.force_login(self.user)
        page = self.client.get(pack.get_absolute_url())
        self.assertContains(page, "Your content for Mama Neema Catering")
        self.assertContains(page, "Posts to copy")
        self.assertContains(page, "<video", html=False)
        self.assertContains(page, "Feed 4:5")

        zipped = self.client.get(reverse("content_packs:download", args=[project.pk, pack.pk]))
        self.assertEqual(zipped["Content-Type"], "application/zip")
        names = zipfile.ZipFile(io.BytesIO(zipped.content)).namelist()
        self.assertIn("posts.txt", names)
        self.assertIn("video.mp4", names)
        self.assertEqual(len([n for n in names if n.startswith("poster-")]), 3)

        stranger = get_user_model().objects.create_user("stranger", password="x-long-pass-3")
        self.client.force_login(stranger)
        self.assertEqual(self.client.get(reverse("content_packs:download", args=[project.pk, pack.pk])).status_code, 404)

    def test_unreadable_website_without_details_fails_clearly(self):
        project = Project.objects.create(owner=self.user, name="Gone",
                                         website_url=f"http://mamaneema.test:{self.port}/missing.html")
        pack = self.run_worker(start_pack(project, "en", consent=True))

        self.assertEqual(pack.status, ContentPack.Status.FAILED)
        self.assertIn("could not read your website", pack.error_message)


class PackRulesTests(PackTestCase):
    def setUp(self):
        super().setUp()
        self.project = Project.objects.create(owner=self.user, name="Duka", business_name="Duka la Juma",
                                              business_details="Tunauza nguo za kisasa Kariakoo.")

    def test_one_pack_at_a_time_per_project(self):
        start_pack(self.project, "sw", consent=True)
        with self.assertRaises(PackAlreadyRunning):
            start_pack(self.project, "sw", consent=True)

    @override_settings(AI_TEXT_API_KEY="", AI_TEXT_BASE_URL="")
    def test_project_without_website_uses_typed_details(self):
        pack = start_pack(self.project, "sw", consent=True)
        for _ in range(6):
            claimed = claim_next_pack()
            if claimed:
                with mock.patch("apps.content_packs.pipeline.tools_available", return_value=False):
                    run_pack_step(claimed)
            ContentPack.objects.filter(pk=pack.pk).update(next_check_at=timezone.now())
        pack.refresh_from_db()

        self.assertEqual(pack.status, ContentPack.Status.COMPLETED, pack.error_message)
        self.assertEqual(pack.posters.count(), 3)
        self.assertTrue(any("no website address" in n for n in pack.notes))
        self.assertTrue(any("video could not be made" in n for n in pack.notes))

    def test_interrupted_step_is_failed(self):
        pack = start_pack(self.project, "sw", consent=True)
        ContentPack.objects.filter(pk=pack.pk).update(
            status=ContentPack.Status.RUNNING, step_started_at=timezone.now() - timedelta(minutes=30))
        self.assertEqual(fail_stale_packs(), 1)
        pack.refresh_from_db()
        self.assertEqual(pack.status, ContentPack.Status.FAILED)

    def test_waiting_pack_is_not_claimed_before_its_time(self):
        pack = start_pack(self.project, "sw", consent=True)
        ContentPack.objects.filter(pk=pack.pk).update(
            status=ContentPack.Status.WAITING, next_check_at=timezone.now() + timedelta(minutes=1))
        self.assertIsNone(claim_next_pack())


class PackViewTests(PackTestCase):
    def setUp(self):
        super().setUp()
        self.project = Project.objects.create(owner=self.user, name="Duka", business_name="Duka la Juma")
        self.client.force_login(self.user)

    def start_url(self, project=None):
        return reverse("content_packs:start", args=[(project or self.project).pk])

    def test_project_page_offers_the_one_click_pack(self):
        response = self.client.get(self.project.get_absolute_url())
        self.assertContains(response, "Make my content")
        self.assertContains(response, 'name="consent"', html=False)

    def test_start_needs_the_owner_to_confirm_it_is_their_business(self):
        response = self.client.post(self.start_url(), {"language": "sw"})
        self.assertRedirects(response, f"{self.project.get_absolute_url()}#pack", fetch_redirect_response=False)
        self.assertFalse(ContentPack.objects.exists())

    def test_start_creates_a_pack_and_shows_progress(self):
        response = self.client.post(self.start_url(), {"language": "en", "consent": "on"})
        pack = ContentPack.objects.get()
        self.assertRedirects(response, pack.get_absolute_url())
        self.assertTrue(pack.consent)
        page = self.client.get(pack.get_absolute_url())
        self.assertContains(page, "Making your content")
        self.assertContains(page, 'http-equiv="refresh"', html=False)

    def test_other_users_cannot_see_or_start_packs(self):
        pack = start_pack(self.project, "sw", consent=True)
        other = get_user_model().objects.create_user("juma", password="x-long-pass-2")
        self.client.force_login(other)
        self.assertEqual(self.client.get(pack.get_absolute_url()).status_code, 404)
        self.assertEqual(self.client.post(self.start_url(), {"language": "sw", "consent": "on"}).status_code, 404)


class ProgressivePackPageTests(PackTestCase):
    def test_posters_show_while_the_video_is_still_being_made(self):
        from django.core.files.base import ContentFile
        from apps.creative_assets.models import Poster

        project = Project.objects.create(owner=self.user, name="Duka")
        pack = ContentPack.objects.create(project=project, language="sw", consent=True,
                                          status=ContentPack.Status.RUNNING, stage=ContentPack.Stage.VIDEO,
                                          captions=[{"text": "Karibu Duka", "hashtags": ["duka"]}])
        poster = Poster(project=project, format="square", headline="Karibu", width=1080, height=1080)
        poster.file.save("p.jpg", ContentFile(image_bytes("JPEG")), save=False)
        poster.save()
        pack.posters.add(poster)
        self.client.force_login(self.user)
        page = self.client.get(pack.get_absolute_url())
        self.assertContains(page, "Making your content")
        self.assertContains(page, "while the video is being made")
        self.assertContains(page, poster.file_url())
        self.assertContains(page, "Karibu Duka")
        self.assertContains(page, 'content="15"')
