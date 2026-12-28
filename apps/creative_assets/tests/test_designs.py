import io

from django.test import SimpleTestCase
from PIL import Image

from apps.creative_assets.designs import LAYOUTS, render_designed_poster
from apps.creative_assets.models import Poster

from .helpers import image_bytes


class DesignedPosterTests(SimpleTestCase):
    def open(self, data):
        image = Image.open(io.BytesIO(data))
        image.load()
        return image

    def test_every_layout_renders_every_size_with_and_without_photo(self):
        for layout in LAYOUTS:
            for size in (Poster.SIZES["feed"], Poster.SIZES["square"], Poster.SIZES["portrait"]):
                for photo in (image_bytes("JPEG", size=(900, 600)), None):
                    with self.subTest(layout=layout, size=size, photo=bool(photo)):
                        data = render_designed_poster(
                            layout, size, headline="Chakula cha harusi kitamu sana kwa wageni wako wote",
                            subtext="Tunapika kwa ajili ya siku yako kubwa, Dar es Salaam",
                            cta="Piga 0712 345 678", brand_color="#0b6e4f", name="Mama Neema Catering",
                            photo_bytes=photo, chips=("Harusi", "Ofisi"))
                        image = self.open(data)
                        self.assertEqual(image.format, "JPEG")
                        self.assertEqual(image.size, size)

    def test_logo_bad_photo_and_odd_colours_do_not_break(self):
        logo = image_bytes("PNG", size=(300, 120), mode="RGBA", color=(0, 90, 60, 255))
        for colour in ("", "not-a-colour", "#ffffff", "#000000"):
            with self.subTest(colour=colour):
                data = render_designed_poster("split", Poster.SIZES["square"], headline="Karibu",
                                              brand_color=colour, name="Duka", photo_bytes=b"not an image",
                                              logo_bytes=logo)
                self.assertEqual(self.open(data).size, Poster.SIZES["square"])

    def test_unknown_layout_is_refused(self):
        with self.assertRaises(KeyError):
            render_designed_poster("nope", (100, 100), headline="x")

    def test_size_labels(self):
        self.assertEqual(Poster(format="feed").size_label, "Feed 4:5")
        self.assertEqual(Poster(format="square").size_label, "Square 1:1")
        self.assertEqual(Poster(format="portrait").size_label, "Status 9:16")
