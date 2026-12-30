# Security policy

## Report privately

Use GitHub's private vulnerability reporting: on the repository, open the Security tab and choose "Report a vulnerability". Please do not describe the problem in a public issue.

Say what you did, what happened and which version `tlab --version` shows. Use made-up files. Do not send a real recording or transcript.

## In scope

The tool reads files that may come from someone else:

- media files, which it hands to ffmpeg.
- slides and reports given with `--material`: `.pdf` through pypdf, `.pptx` and `.docx` as below, and plain text.
- `.docx` files (platform transcripts and templates), which it unzips and reads with regular expressions. `tlab docx` copies a template's other parts into the new file.
- jobs files and work folders, which it reads as JSON, WAV and NumPy archives.

`tlab edit` serves a page on 127.0.0.1. Any website open in the same browser can try to reach it. It should get nothing: the address holds a random key, and the server checks the key, the host name, the origin and the type of every request. The text of a call is never put into the page as HTML.

`tlab finder` writes a Quick Action to `~/Library/Services/Transcribe.workflow` and touches nothing else there.

The tool does not execute content from the files it reads. Reports of a way to make it run code, write outside the work folder and the files named on the command line, let another website or another computer read a call, or send data anywhere are welcome, as are files that make it exhaust the machine.

A flaw in ffmpeg, a model library or a model belongs with that project.
