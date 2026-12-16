"""Small integration checks for the trained role model."""

import copy
import json
import unittest
from pathlib import Path

from common.format import check_format
import warnings
from unittest import mock

from roles import assign_roles as module
from roles.assign_roles import (
    DEFAULT_MODEL,
    _decide_roles,
    _pairwise_probabilities,
    assign_roles,
)


ROOT = Path(__file__).resolve().parents[1]


class _FakeModel:
    """P(Doctor) = share of words that are 'you' (enough for routing tests)."""

    classes_ = ["Doctor", "Patient"]

    def predict_proba(self, documents):
        rows = []
        for doc in documents:
            words = doc.lower().split()
            p = min(0.99, max(0.01, words.count("you") / max(len(words), 1) * 3))
            rows.append([p, 1 - p])
        return rows


def _dialogue(turns):
    return {
        "dialogue_id": "t",
        "source": "test",
        "reference_note": None,
        "segments": [
            {"id": i, "start": None, "end": None, "speaker": spk, "gold_role": None,
             "role": None, "role_prob": None, "text": text}
            for i, (spk, text) in enumerate(turns)
        ],
    }


class DecisionRuleTest(unittest.TestCase):
    def test_pairwise_probabilities_are_complementary(self):
        probabilities = _pairwise_probabilities([0.8, 0.3])
        self.assertAlmostEqual(sum(probabilities), 1.0)
        self.assertGreater(probabilities[0], 0.5)

    def test_two_speakers_one_doctor_even_if_both_low(self):
        roles = _decide_roles(_pairwise_probabilities([0.2, 0.1]))
        self.assertEqual(sorted(roles), ["Doctor", "Patient"])

    def test_three_speakers_exactly_one_doctor(self):
        self.assertEqual(_decide_roles([0.7, 0.8, 0.6]), ["Patient", "Doctor", "Patient"])
        self.assertEqual(_decide_roles([0.1, 0.2, 0.3]), ["Patient", "Patient", "Doctor"])

    def test_single_speaker_threshold(self):
        self.assertEqual(_decide_roles([0.7]), ["Doctor"])
        self.assertEqual(_decide_roles([0.3]), ["Patient"])


class RoutingWithFakeModelTest(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.object(module, "_load_bundle", return_value={"model": _FakeModel()})
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_three_speakers(self):
        d = assign_roles(_dialogue([
            ("S0", "how are you , can you tell me what brought you in"),
            ("S1", "my knee hurts since monday"),
            ("S2", "he fell on the stairs"),
            ("S0", "do you take anything for it"),
        ]))
        self.assertTrue(check_format(d))
        roles = {s["speaker"]: s["role"] for s in d["segments"]}
        self.assertEqual(roles, {"S0": "Doctor", "S1": "Patient", "S2": "Patient"})

    def test_single_speaker_warns(self):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            d = assign_roles(_dialogue([("S0", "my knee hurts"), ("S0", "since monday")]))
        self.assertTrue(check_format(d))
        self.assertTrue(any(issubclass(w.category, RuntimeWarning) for w in caught))
        self.assertEqual({s["role"] for s in d["segments"]}, {"Patient"})

    def test_rejects_empty_text(self):
        with self.assertRaises(ValueError):
            assign_roles(_dialogue([("S0", "  ")]))


class AssignRolesTest(unittest.TestCase):

    @unittest.skipUnless(DEFAULT_MODEL.exists(), "Eğitilmiş yerel model bulunamadı")
    def test_example_dialogue(self):
        source = json.loads(
            (ROOT / "common" / "ornek_diyalog.json").read_text(encoding="utf-8")
        )
        result = assign_roles(copy.deepcopy(source))
        self.assertTrue(check_format(result))
        roles_by_speaker = {}
        for segment in result["segments"]:
            roles_by_speaker.setdefault(segment["speaker"], segment["role"])
            self.assertEqual(roles_by_speaker[segment["speaker"]], segment["role"])
        self.assertEqual(roles_by_speaker, {"A": "Doctor", "B": "Patient"})

    @unittest.skipUnless(DEFAULT_MODEL.exists(), "Eğitilmiş yerel model bulunamadı")
    def test_person1_asr_example(self):
        source = json.loads(
            (ROOT / "asr" / "asr_001.json").read_text(encoding="utf-8")
        )
        result = assign_roles(copy.deepcopy(source))
        self.assertTrue(check_format(result))
        roles_by_speaker = {
            segment["speaker"]: segment["role"] for segment in result["segments"]
        }
        # Person 1's README identifies SPEAKER_00 as the clinician.
        self.assertEqual(
            roles_by_speaker,
            {"SPEAKER_00": "Doctor", "SPEAKER_01": "Patient"},
        )


if __name__ == "__main__":
    unittest.main()
