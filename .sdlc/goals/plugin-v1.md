---
id: plugin-v1
title: Nivesh as a free public Claude Code plugin (first version)
lane: auto
verify_command: "make check"
auto_ok: false
status: proposed
---

Anyone with Claude Code and uv can install Nivesh from GitHub, set it up with their own data, and get a
stock view and a portfolio review from plain-English prompts, India first. Design approved by the owner:
this repo is the plugin; MIT license; verdicts shown with a not-advice disclaimer.
Out of scope: HDFC CSV preset (#137), secrets registry (#142), new providers, broker MCPs, cloud setup.

## Done when
- [ ] A clean profile can add the marketplace and install the plugin, with uv as the only prerequisite.
- [ ] Setup creates config and data outside the plugin folder and lists what is ready or missing.
- [ ] "Should I buy Reliance now?" routes to the stock skill and returns a number-checked note with a verdict and disclaimer.
- [ ] A holdings CSV returns allocation, concentration and per-holding views, or says what is missing.
- [ ] It works without paid keys and says what is unavailable.
- [ ] The repo has a LICENSE, install instructions and a disclaimer, with no personal data or secrets.
- [ ] make check passes.
