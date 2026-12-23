---
kind: "acceptance"
goal: "plugin-v1"
verify_command: "make check"
drafted: false
criteria_sha256: "bd7fe6018f1fcc1e261098c98f38e20520bb1cdf36163b8f217ac8d552d97f33"
---
## Done when
- [ ] A clean profile can add the marketplace and install the plugin, with uv as the only prerequisite.
- [ ] Setup creates config and data outside the plugin folder and lists what is ready or missing.
- [ ] "Should I buy Reliance now?" routes to the stock skill and returns a number-checked note with a verdict and disclaimer.
- [ ] A holdings CSV returns allocation, concentration and per-holding views, or says what is missing.
- [ ] It works without paid keys and says what is unavailable.
- [ ] The repo has a LICENSE, install instructions and a disclaimer, with no personal data or secrets.
- [ ] make check passes.
