#!/usr/bin/env python3
"""Write a long invented call whose decisions change near the end.

It is long enough that the reader splits it into several parts.
Usage: make_long_vtt.py OUTPUT.vtt
"""
import sys

TOPICS = [
    "the projector", "the parking spaces", "the name badges", "the slides", "the wifi",
    "the stairs", "the whiteboards", "the heating", "the sign at the door", "the chairs",
]
CHATTER = [
    ("Ines", "On {t}, last year it was more or less fine, a couple of people mentioned it and then nobody brought it up again."),
    ("Tomas", "Yes, I remember {t}. It took a while on the first morning, and after the break it had sorted itself out."),
    ("Ines", "Right, and the group before us had the same experience with {t}, so I would not worry about it."),
    ("Tomas", "Good. I only mention {t} because it came up in the comments, and most of the comments were kind."),
]
PLANTED = {
    10: [("Ines", "So the training day is on the 17th of September, agreed?"), ("Tomas", "Agreed, the 17th.")],
    20: [("Ines", "I'll book the room by the 1st of September."), ("Tomas", "Thanks.")],
    45: [("Ines", "Can you order lunch for twenty people?"), ("Tomas", "Yes, I'll order the lunch.")],
    70: [("Ines", "And the feedback form?"), ("Tomas", "I'll write the feedback form.")],
    100: [("Tomas", "I'll send the invitations as soon as the room is confirmed."), ("Ines", "Perfect.")],
    150: [("Tomas", "Wait, the 17th clashes with the fire drill. Can we do the 24th of September?"), ("Ines", "Yes, the 24th then. That's final.")],
    155: [("Ines", "Forget the lunch order, the canteen is covering it."), ("Tomas", "Great, I'll drop it.")],
    160: [("Tomas", "I'm short on time that week. Could you take the feedback form instead of me?"), ("Ines", "Sure, I'll do it by the 20th of September.")],
}


def stamp(value):
    return f"{value // 3600:02d}:{value % 3600 // 60:02d}:{value % 60:02d}.000"


def main():
    out, now = ["WEBVTT", ""], 0
    for step in range(170):
        topic = TOPICS[step % len(TOPICS)]
        lines = PLANTED.get(step) or [(who, text.format(t=topic)) for who, text in CHATTER]
        for who, text in lines:
            out += [f"{stamp(now)} --> {stamp(now + 7)}", f"<v {who}>{text}</v>", ""]
            now += 8
    with open(sys.argv[1], "w", encoding="utf-8") as handle:
        handle.write("\n".join(out))


if __name__ == "__main__":
    main()
