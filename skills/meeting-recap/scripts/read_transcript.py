#!/usr/bin/env python3
"""Print a meeting transcript as plain text, one speaker turn per line.

Reads .vtt, .srt, .txt, .md and .docx. Standard library only. It reads the one
file it is given, writes to standard output, and never touches the network.

Usage: read_transcript.py FILE [--part N]

Long transcripts come in parts. The first line of the output says how many.
"""
import argparse
import html
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

PART_CHARS = 20_000
MAX_BYTES = 50 * 1024 * 1024
MAX_TURN_SECONDS = 60  # start a new line this often, so times stay useful

TIMING = re.compile(
    r"^\s*((?:\d+:)?\d{1,2}:\d{2}[.,]\d{1,3})\s*-->\s*((?:\d+:)?\d{1,2}:\d{2}[.,]\d{1,3})"
)
VOICE = re.compile(r"<v(?:\.[^\s>]*)?\s+([^>]+)>")
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


class TranscriptError(Exception):
    pass


def decode(data):
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")


def seconds(stamp):
    total = 0.0
    for piece in stamp.replace(",", ".").split(":"):
        total = total * 60 + float(piece)
    return total


def clock(value):
    value = int(value)
    return f"{value // 3600:02d}:{value % 3600 // 60:02d}:{value % 60:02d}"


def cue_pieces(lines):
    """Split the text of one cue into (speaker or None, text) pieces."""
    text = " ".join(line.strip() for line in lines if line.strip())
    pieces, speaker, position = [], None, 0
    for match in VOICE.finditer(text):
        pieces.append((speaker, text[position:match.start()]))
        speaker, position = html.unescape(match.group(1)).strip(), match.end()
    pieces.append((speaker, text[position:]))
    cleaned = []
    for name, words in pieces:
        words = html.unescape(re.sub(r"</?[a-zA-Z][^>]*>|<[\d:.]+>", "", words))
        words = re.sub(r"\s+", " ", words).strip()
        if words:
            cleaned.append((name, words))
    return cleaned


def read_cues(text):
    """Turn WebVTT or SubRip text into lines like '[00:01:05] Name: words'."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    turns, notes, index = [], [], 0
    while index < len(lines):
        line = lines[index]
        timing = TIMING.match(line)
        if timing:
            index += 1
            body = []
            while index < len(lines) and lines[index].strip():
                if TIMING.match(lines[index]):
                    # Cue with no blank line before it: drop its number, if any.
                    if body and body[-1].strip().isdigit():
                        body.pop()
                    break
                body.append(lines[index])
                index += 1
            start = seconds(timing.group(1))
            for speaker, words in cue_pieces(body):
                last = turns[-1] if turns else None
                named_inline = re.match(r"^[^\s:][^:]{0,40}:\s", words)
                same = (
                    last
                    and last["speaker"] == speaker
                    and start - last["start"] < MAX_TURN_SECONDS
                    and not (speaker is None and named_inline)
                )
                if same:
                    # Rolling captions repeat the previous line.
                    if words != last["last"]:
                        last["words"].append(words)
                        last["last"] = words
                else:
                    turns.append(
                        {"start": start, "speaker": speaker, "words": [words], "last": words}
                    )
            continue
        if line.startswith("NOTE") or (index == 0 and line.startswith("WEBVTT")):
            note = re.sub(r"^(NOTE|WEBVTT)[\s-]*", "", line).strip()
            index += 1
            while index < len(lines) and lines[index].strip():
                if TIMING.match(lines[index]):
                    break
                note += " " + lines[index].strip()
                index += 1
            if note.strip():
                notes.append("(file note) " + note.strip())
            continue
        index += 1
    if not turns:
        raise TranscriptError("no captions found in this file")
    out = list(notes)
    for turn in turns:
        name = f"{turn['speaker']}: " if turn["speaker"] else ""
        out.append(f"[{clock(turn['start'])}] {name}{' '.join(turn['words'])}")
    return out


def read_docx(path):
    try:
        with zipfile.ZipFile(path) as archive:
            info = archive.getinfo("word/document.xml")
            if info.file_size > MAX_BYTES:
                raise TranscriptError("the document is too large")
            data = archive.read(info)
    except (zipfile.BadZipFile, KeyError) as error:
        raise TranscriptError("this is not a readable .docx file") from error
    if b"<!DOCTYPE" in data or b"<!ENTITY" in data:
        raise TranscriptError("the document contains XML declarations Word never writes")
    try:
        root = ET.fromstring(data)
    except ET.ParseError as error:
        raise TranscriptError("this is not a readable .docx file") from error
    out = []
    for paragraph in root.iter(W + "p"):
        text = ""
        for node in paragraph.iter():
            if node.tag == W + "t":
                text += node.text or ""
            elif node.tag == W + "tab":
                text += "\t"
            elif node.tag in (W + "br", W + "cr"):
                text += "\n"
        out.extend(line.rstrip() for line in text.split("\n") if line.strip())
    return out


def read(path):
    path = Path(path)
    if not path.is_file():
        raise TranscriptError(f"file not found: {path}")
    if path.stat().st_size > MAX_BYTES:
        raise TranscriptError("the file is larger than 50 MB")
    suffix = path.suffix.lower()
    if suffix == ".docx":
        lines = read_docx(path)
    elif suffix == ".doc":
        raise TranscriptError("old .doc files are not supported; save it as .docx")
    else:
        data = path.read_bytes()
        if data[:4] in (b"PK\x03\x04", b"%PDF"):
            raise TranscriptError("this is not a text transcript")
        text = decode(data)
        if suffix in (".vtt", ".srt") or text.lstrip().startswith("WEBVTT"):
            lines = read_cues(text)
        else:
            lines = [line.rstrip() for line in text.splitlines() if line.strip()]
    if not lines:
        raise TranscriptError("the file has no text")
    return lines


def split_parts(lines):
    parts, current, size = [], [], 0
    for line in lines:
        # A transcript pasted as one huge line still has to fit in parts.
        for start in range(0, len(line), PART_CHARS):
            chunk = line[start : start + PART_CHARS]
            if current and size + len(chunk) + 1 > PART_CHARS:
                parts.append(current)
                current, size = [], 0
            current.append(chunk)
            size += len(chunk) + 1
    parts.append(current)
    return parts


def main():
    parser = argparse.ArgumentParser(description="Print a meeting transcript as plain text.")
    parser.add_argument("file")
    parser.add_argument("--part", type=int, default=1)
    options = parser.parse_args()
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    try:
        parts = split_parts(read(options.file))
        if not 1 <= options.part <= len(parts):
            raise TranscriptError(f"there is no part {options.part}; the file has {len(parts)}")
    except (TranscriptError, OSError) as error:
        print(f"Cannot read the transcript: {error}", file=sys.stderr)
        return 1
    print(f"=== part {options.part} of {len(parts)} ===")
    print("\n".join(parts[options.part - 1]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
