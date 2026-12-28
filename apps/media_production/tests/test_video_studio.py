import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.content_packs.models import ContentPack
from apps.media_production.models import VideoRender
from apps.projects.models import Project

from .helpers import requires_ffmpeg


def clip(size, fmt, seconds=1):
    folder = Path(tempfile.mkdtemp())
    out = folder / f"clip.{fmt}"
    codec = ["-c:v", "libx264", "-pix_fmt", "yuv420p"] if fmt == "mp4" else ["-c:v", "libvpx-vp9", "-deadline", "realtime"]
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"color=c=navy:s={size[0]}x{size[1]}:d={seconds}:r=15",
                    *codec, str(out)], check=True)
    data = out.read_bytes()
    shutil.rmtree(folder, ignore_errors=True)
    return SimpleUploadedFile(f"video.{fmt}", data, content_type=f"video/{fmt}")


def plan(photo="", music=None):
    return json.dumps({"aspect": "portrait", "brand": "#1b4c8c", "bars": True, "chip": True,
                       "scenes": [{"duration": 1, "text": "Karibu", "caption": "", "photo": photo}],
                       "endCard": {"on": False, "cta": ""}, "music": {"id": music}})


@requires_ffmpeg
class VideoStudioTests(TestCase):
    def setUp(self):
        media_root = tempfile.mkdtemp()
        media = override_settings(MEDIA_ROOT=media_root)
        media.enable()
        self.addCleanup(media.disable)
        self.addCleanup(shutil.rmtree, media_root, ignore_errors=True)
        self.user = get_user_model().objects.create_user("neema", password="x-long-pass-1")
        self.project = Project.objects.create(owner=self.user, name="Mama Neema")
        self.pack = ContentPack.objects.create(project=self.project, language="sw", consent=True,
                                               status=ContentPack.Status.COMPLETED, stage=ContentPack.Stage.DONE)
        self.url = reverse("media_production:studio_save", args=[self.project.pk])
        self.client.force_login(self.user)

    def save(self, **data):
        fields = {"aspect": "portrait", "design": plan(), "video": clip((720, 1280), "mp4"), "pack": self.pack.pk}
        fields.update(data)
        return self.client.post(self.url, fields)

    def test_studio_pages(self):
        page = self.client.get(reverse("media_production:studio_new", args=[self.project.pk]) + f"?pack={self.pack.pk}")
        self.assertContains(page, "Video studio")
        self.assertContains(page, "video-studio.js")
        self.assertEqual(page.context["data"]["packId"], self.pack.pk)
        self.assertTrue(page.context["data"]["start"]["scenes"])
        self.assertContains(self.client.get(self.pack.get_absolute_url()), "Make the video")

    def test_saving_an_mp4_makes_a_finished_video_in_the_pack(self):
        response = self.save()
        self.assertEqual(response.status_code, 200, response.content)
        video = VideoRender.objects.get(pk=response.json()["id"])
        self.assertEqual((video.status, video.source, video.width, video.height), ("completed", "browser", 720, 1280))
        self.assertEqual(video.quality, "preview")
        self.assertEqual(video.extension, "mp4")
        self.assertAlmostEqual(video.duration, 1, delta=0.3)
        self.assertEqual(video.design["scenes"][0]["text"], "Karibu")
        self.pack.refresh_from_db()
        self.assertEqual(self.pack.video_id, video.pk)
        edit = self.client.get(response.json()["editUrl"])
        self.assertEqual(edit.context["data"]["design"]["scenes"][0]["text"], "Karibu")
        self.assertEqual(self.client.get(video.file_url()).status_code, 200)

    def test_webm_gets_its_length_and_saving_again_replaces_the_file(self):
        first = self.save(video=clip((720, 1280), "webm")).json()["id"]
        video = VideoRender.objects.get(pk=first)
        self.assertEqual(video.extension, "webm")
        self.assertGreater(video.duration, 0.5)
        old = video.file.name
        response = self.save(video_pk=first, video=clip((1080, 1920), "mp4"))
        video.refresh_from_db()
        self.assertEqual(response.json()["id"], first)
        self.assertEqual((video.width, video.quality, video.extension), (1080, "final", "mp4"))
        self.assertFalse(video.file.storage.exists(old))

    def test_bad_saves_are_refused(self):
        cases = [
            {"aspect": "round"},
            {"video": clip((640, 480), "mp4")},
            {"video": SimpleUploadedFile("video.mp4", b"not a video", content_type="video/mp4")},
            {"design": "nope"},
            {"design": plan(photo="https://evil.example/x.jpg")},
            {"design": plan(music=999)},
        ]
        for case in cases:
            with self.subTest(case=list(case)):
                self.assertEqual(self.save(**case).status_code, 400)
        self.assertFalse(VideoRender.objects.exists())

    def test_only_the_owner(self):
        other = get_user_model().objects.create_user("juma", password="x-long-pass-2")
        self.client.force_login(other)
        self.assertEqual(self.save().status_code, 404)
        self.assertEqual(self.client.get(reverse("media_production:studio_new", args=[self.project.pk])).status_code, 404)
