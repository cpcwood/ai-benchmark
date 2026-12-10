# ai-benchmark

- `python3 -m unittest discover -s tests -t .` runs the tests. Run it before finishing.
- `python3 -m bench` starts paid model sessions. Do not run it unless asked.
- Python 3.9+, standard library only. One module per benchmark in `bench/`, `claude.py` is the only place that calls the CLI, `summary.py` is pure.
- Results must hold no hostnames, usernames, IP addresses, session identifiers, file paths, gateway addresses or model responses. `timeline.py` keeps numbers and drops every string not listed in `STRING_KEYS`; add to that list only fixed labels.
- `runs.jsonl` holds raw values, as many as the CLI gives; derived figures belong in `summary.py`.
- Changing a prompt, a pinned commit or session flags makes old and new results incomparable. Say so in the commit.
- Never edit files under `results/` by hand.
