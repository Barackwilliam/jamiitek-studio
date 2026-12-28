import json

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase

from apps.business_profiles.models import BusinessProfile, FactKey, ProfileFact
from apps.content_packs.writing import clean_pack, fallback_texts, flag_texts, pack_facts, write_pack
from apps.marketing_content.validation import InvalidOutput
from apps.projects.models import Project
from integrations.ai import ProviderUnavailable, TextGenerationResult

FACTS = [
    {"ref": "F1", "key": "business_name", "label": "Business name", "value": "Mama Neema Catering"},
    {"ref": "F2", "key": "description", "label": "Description",
     "value": "Chakula cha sherehe na ofisi kwa ladha ya nyumbani. Tunapika kila siku."},
    {"ref": "F3", "key": "offering", "label": "Product or service", "value": "Sherehe za harusi"},
    {"ref": "F4", "key": "phone", "label": "Phone number", "value": "0712 345 678"},
]


def ai_answer(**overrides):
    data = {
        "posters": [{"headline": "Ladha ya nyumbani", "subtext": "Sherehe za harusi", "call_to_action": "Piga 0712 345 678"}] * 3,
        "captions": [{"text": "Karibu Mama Neema.", "hashtags": ["#harusi", "harusi", "Dar es"]}] * 3,
        "script": {"title": "Mama Neema", "scenes": [{"voiceover": "Karibu.", "on_screen_text": "Karibu", "duration_seconds": 5}]},
    }
    data.update(overrides)
    return json.dumps(data)


class FakeProvider:
    name = "fake"

    def __init__(self, *answers, error=None):
        self.answers, self.error, self.calls = list(answers), error, 0

    def generate(self, request):
        self.calls += 1
        if self.error:
            raise self.error
        return TextGenerationResult(text=self.answers.pop(0), provider="fake", model="m", usage={})


class FallbackTextTests(SimpleTestCase):
    def test_fallback_uses_only_the_facts(self):
        texts = flag_texts(fallback_texts(FACTS, "sw"), FACTS)

        self.assertEqual(len(texts["posters"]), 3)
        self.assertEqual(len(texts["captions"]), 3)
        self.assertEqual(texts["posters"][0]["call_to_action"], "Piga 0712 345 678")
        self.assertEqual(texts["posters"][1]["headline"], "Sherehe za harusi")
        self.assertTrue(texts["script"]["scenes"])
        # Nothing the facts do not support is claimed.
        self.assertFalse(any(p["flags"] for p in texts["posters"]))
        self.assertFalse(any(c["flags"] for c in texts["captions"]))
        self.assertEqual(texts["script_flags"], [])

    def test_fallback_without_phone_invites_in_general_words(self):
        texts = fallback_texts(FACTS[:3], "en")
        self.assertEqual(texts["posters"][0]["call_to_action"], "Get in touch today")

    def test_long_offerings_are_not_cut_mid_word_on_screen(self):
        facts = FACTS + [{"ref": "F5", "key": "offering", "label": "x",
                          "value": "Chakula cha harusi kwa mtu mmoja pamoja na vinywaji vyote"}]
        texts = fallback_texts(facts, "sw")
        for scene in texts["script"]["scenes"]:
            self.assertNotIn("…", scene["on_screen_text"])


class CleanPackTests(SimpleTestCase):
    def test_hashtags_are_cleaned_and_script_validated(self):
        texts = clean_pack(json.loads(ai_answer()), {"F1"})
        self.assertEqual(texts["captions"][0]["hashtags"], ["harusi", "Dares"])
        self.assertEqual(texts["script"]["scenes"][0]["on_screen_text"], "Karibu")

    def test_missing_parts_are_rejected(self):
        with self.assertRaises(InvalidOutput):
            clean_pack(json.loads(ai_answer(posters=[])), set())
        with self.assertRaises(InvalidOutput):
            clean_pack(json.loads(ai_answer(script="no")), set())


class WritePackTests(SimpleTestCase):
    def test_uses_the_ai_answer(self):
        texts, used_ai, note = write_pack(FACTS, "sw", provider=FakeProvider(ai_answer()))
        self.assertTrue(used_ai)
        self.assertEqual(note, "")
        self.assertEqual(texts["posters"][0]["headline"], "Ladha ya nyumbani")

    def test_retries_once_then_falls_back_on_unusable_answers(self):
        provider = FakeProvider("not json", "still not json")
        texts, used_ai, note = write_pack(FACTS, "sw", provider=provider)
        self.assertFalse(used_ai)
        self.assertEqual(provider.calls, 2)
        self.assertIn("could not be used", note)
        self.assertEqual(len(texts["posters"]), 3)

    def test_provider_errors_fall_back_to_fact_texts(self):
        texts, used_ai, note = write_pack(FACTS, "sw", provider=FakeProvider(error=ProviderUnavailable()))
        self.assertFalse(used_ai)
        self.assertIn("busy", note)
        self.assertEqual(texts["posters"][0]["call_to_action"], "Piga 0712 345 678")


class PackFactsTests(TestCase):
    def test_confirmed_then_website_suggestions_never_rejected(self):
        user = get_user_model().objects.create_user("neema", password="x-long-pass-1")
        project = Project.objects.create(owner=user, name="Mama Neema", business_name="Mama Neema",
                                         business_details="Tunapika kwa harusi.")
        profile = BusinessProfile.objects.create(project=project)
        add = lambda key, value, status: ProfileFact.objects.create(  # noqa: E731
            profile=profile, key=key, value=value, source=ProfileFact.Source.WEBSITE, status=status)
        add(FactKey.PHONE, "0712 345 678", ProfileFact.Status.SUGGESTED)
        add(FactKey.OFFERING, "Keki", ProfileFact.Status.CONFIRMED)
        add(FactKey.PRICE, "TZS 99,000", ProfileFact.Status.REJECTED)
        add(FactKey.BRAND_COLOR, "#0b6e4f", ProfileFact.Status.CONFIRMED)

        facts = pack_facts(project)
        values = [f["value"] for f in facts]

        self.assertEqual(values[0], "Mama Neema")
        self.assertLess(values.index("Keki"), values.index("0712 345 678"))
        self.assertNotIn("TZS 99,000", values)
        self.assertNotIn("#0b6e4f", values)
        self.assertIn("Tunapika kwa harusi.", values)
        self.assertEqual([f["ref"] for f in facts], [f"F{i}" for i in range(1, len(facts) + 1)])
