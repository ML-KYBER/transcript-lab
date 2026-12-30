# A page in the browser, from your own Mac

## Context

Settling a place means hearing it, seeing what the models heard and choosing. In Terminal that took four commands for each place. An app of its own would have to be built, signed and kept up to date.

## Decision

`tlab edit` starts a small web server on the Mac, with nothing but Python's standard library, and opens its page in the browser. The page is plain JavaScript in one file, without a library or a build step. Everything goes to `final.txt`, a text file you can also open anywhere else.

A server on your own machine can be reached by every website you have open, unless it takes care. So it answers only at 127.0.0.1, only at an address with a random key, only under its own host name, and it takes changes only from its own page.

## Consequence

There is nothing to install and nothing leaves the machine. A Terminal window stays open while you work. The same page, without a server behind it, is the demo on the web.
