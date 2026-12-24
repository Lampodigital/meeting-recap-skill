import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "skills/meeting-recap/scripts/read_transcript.py"
EXAMPLES = ROOT / "examples"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_docx import make_docx  # noqa: E402


def run(path, *extra):
    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(path), *extra], capture_output=True, encoding="utf-8"
    )
    return result.returncode, result.stdout, result.stderr


class ReadTranscript(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)

    def write(self, name, data):
        path = Path(self.folder.name) / name
        path.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
        return path

    def body(self, path, *extra):
        code, out, err = run(path, *extra)
        self.assertEqual(code, 0, err)
        return out.splitlines()[1:]

    def fails(self, path, words, *extra):
        code, out, err = run(path, *extra)
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn(words, err)
        self.assertNotIn("Traceback", err)

    def test_every_example_is_read(self):
        files = [p for p in EXAMPLES.iterdir() if p.is_file()]
        self.assertEqual(len(files), 5)
        for path in files:
            self.assertGreater(len(self.body(path)), 10, path.name)

    def test_vtt_joins_cues_of_one_speaker(self):
        lines = self.body(EXAMPLES / "01-website-relaunch.vtt")
        self.assertTrue(any("printer yesterday, so that one's off the list." in x for x in lines))
        self.assertFalse(any("-->" in x or "<v" in x for x in lines))

    def test_vtt_two_voices_in_one_cue(self):
        path = self.write("a.vtt", "WEBVTT\n\n00:01.000 --> 00:02.000\n<v Ann>Hi &amp; bye <v Bo>Yes\n")
        self.assertEqual(self.body(path), ["[00:00:01] Ann: Hi & bye", "[00:00:01] Bo: Yes"])

    def test_vtt_teams_ids_settings_and_styles(self):
        path = self.write(
            "a.vtt",
            "\ufeffWEBVTT\r\n\r\nSTYLE\r\n::cue { color: red }\r\n\r\nab-12/3-0\r\n"
            "00:00:03.000 --> 00:00:04.000 align:start\r\n<v Ann Lee>One</v>\r\n",
        )
        self.assertEqual(self.body(path), ["[00:00:03] Ann Lee: One"])

    def test_rolling_captions_are_not_repeated(self):
        path = self.write(
            "a.vtt",
            "WEBVTT\n\n00:01.000 --> 00:02.000\nsame words\n\n00:02.000 --> 00:03.000\nsame words\n",
        )
        self.assertEqual(self.body(path), ["[00:00:01] same words"])

    def test_srt_without_blank_lines(self):
        path = self.write(
            "a.srt",
            "1\n00:00:01,000 --> 00:00:02,000\nAnn: one\n2\n00:00:02,000 --> 00:00:03,000\nBo: two\n",
        )
        self.assertEqual(self.body(path), ["[00:00:01] Ann: one", "[00:00:02] Bo: two"])

    def test_numbers_spoken_alone_are_kept(self):
        path = self.write("a.srt", "1\n00:00:01,000 --> 00:00:02,000\n4200\n\n2\n00:00:02,000 --> 00:00:03,000\nyes\n")
        self.assertEqual(self.body(path), ["[00:00:01] 4200 yes"])

    def test_docx_gives_the_same_text(self):
        source = EXAMPLES / "05-community-garden.txt"
        path = Path(self.folder.name) / "garden.docx"
        make_docx(source.read_text(encoding="utf-8"), path)
        self.assertEqual(self.body(path), self.body(source))

    def test_encodings(self):
        for encoding in ("utf-16", "cp1252", "utf-8-sig"):
            path = self.write("a.txt", "Zoé: perché no?".encode(encoding))
            self.assertEqual(self.body(path), ["Zoé: perché no?"], encoding)

    def test_long_file_comes_in_parts_and_loses_nothing(self):
        original = [f"Ann: line {n} " + "word " * 20 for n in range(1000)]
        path = self.write("a.txt", "\n".join(original))
        code, out, _ = run(path)
        total = int(out.splitlines()[0].split()[4])
        self.assertGreater(total, 1)
        joined = []
        for part in range(1, total + 1):
            joined += self.body(path, "--part", str(part))
        self.assertEqual(joined, [x.rstrip() for x in original])
        self.fails(path, "there is no part", "--part", str(total + 1))

    def test_clear_errors(self):
        self.fails(Path(self.folder.name) / "none.txt", "file not found")
        self.fails(self.write("a.txt", ""), "no text")
        self.fails(self.write("a.vtt", "WEBVTT\n"), "no captions")
        self.fails(self.write("a.docx", "not a zip"), "not a readable .docx")
        self.fails(self.write("a.doc", "x"), "save it as .docx")
        self.fails(self.write("a.txt", b"%PDF-1.7"), "not a text transcript")

    def test_docx_with_entities_is_refused(self):
        path = Path(self.folder.name) / "bad.docx"
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("word/document.xml", '<!DOCTYPE a [<!ENTITY b "c">]><a>&b;</a>')
        self.fails(path, "XML declarations")


if __name__ == "__main__":
    unittest.main()
