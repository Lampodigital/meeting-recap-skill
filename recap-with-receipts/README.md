# Recap with Receipts

Give Claude a meeting transcript and get the recap: who was there, what was decided, who does what by when, what is still open, and a follow-up email draft.

Each action item comes with the line it was taken from, so you can check it without rereading the meeting. If nobody took a task, the owner is "Not assigned". If no date was said, you get "No date". A meeting with no action items gets a recap that says so.

It reads VTT, SRT, TXT, Markdown and DOCX files, or text you paste into the chat. The recap comes in the language you write in.

## Try it

- `Recap of standup.vtt`
- `What did I promise in client-call.docx? Give me the action items and an email for the client. I'm Priya.`
- `Riassumi la riunione in fornitore.srt e prepara la mail per il fornitore.`

## What it runs and sends

The plugin is one file of written instructions. It has no program, server or account, and it collects nothing. Claude reads the transcript like any other file you give it, under the terms of your Claude plan. For a DOCX file Claude may ask to run `unzip` and `sed` on your computer to get the text out. It saves files and sends emails only if you ask.

The skill works from files. If you ask for a call by name and have a tool connected that can fetch transcripts, Claude can use that too. The instructions name the tools of [Recapino](https://recapino.app), a paid Mac app that records and transcribes calls. We make Recapino. You don't need it to use this plugin.

The [privacy policy](PRIVACY.md) says the same in more detail.

## Known limits

- If the transcription got a name or a number wrong, the recap may repeat the mistake.
- Without speaker names, tasks go to "Speaker 1", "Speaker 2" and so on.
- If Claude can't open a DOCX file where you use it, paste the text or save the file as TXT.
- Read the email before you send it.

## Help

Example transcripts, their outputs and the tests are in the [repository](https://github.com/Lampodigital/meeting-recap-skill). For problems, questions or security reports, [open an issue](https://github.com/Lampodigital/meeting-recap-skill/issues). Please don't paste a real transcript.

## License

MIT
