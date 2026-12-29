# Security policy

## Report privately

Use GitHub's private vulnerability reporting: on the repository, open the Security tab and choose "Report a vulnerability". Please do not describe the problem in a public issue.

Say what you did, what happened and which version `tlab --version` shows. Use made-up files. Do not send a real recording or transcript.

## In scope

The tool reads files that may come from someone else:

- media files, which it hands to ffmpeg.
- `.docx` files (platform transcripts and templates), which it unzips and reads with regular expressions. `tlab docx` copies a template's other parts into the new file.
- jobs files and work folders, which it reads as JSON, WAV and NumPy archives.

It does not execute content from these files. Reports of a way to make it run code, write outside the work folder and the files named on the command line, or send data anywhere are welcome, as are files that make it exhaust the machine.

A flaw in ffmpeg, a model library or a model belongs with that project.
