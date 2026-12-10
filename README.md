# VeriAPI

An interactive command-line tool for testing REST APIs, built by **Team Veritas** for the IT26210 (DEVASC) Alternative Assessment.

Type a request at the prompt and VeriAPI sends it over HTTPS, works out whether the answer is JSON, XML or plain text, and prints a clear, formatted result. It can also query a network device over NETCONF, and post test summaries to a Webex Teams room. A Jenkins pipeline runs the unit tests on every commit.

> Status: work in progress (skeleton). Sections marked TODO are filled in as features are finished.

## Team

| Member | Scrum role | Technical role |
|---|---|---|
| Micah Ellaine G. Estabillo | Scrum Leader | REST request engine, response parser |
| Realeen A. Bravo | Recorder, QA | NETCONF module, unit tests, documentation |
| Emcel Jules V. Gadut | Developer | Interactive CLI, output formatting, Jenkins CI/CD, Webex integration |

## Quick start

```
git clone https://github.com/<owner>/<repo>.git
cd <repo>
python -m venv .venv
.venv\Scripts\activate          # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python main.py
```

Example session:

```
veriapi> GET https://api.github.com/users/octocat
veriapi> header Accept application/json
veriapi> POST https://httpbin.org/post {"name": "veritas"}
veriapi> history
veriapi> exit
```

Type `help` at the prompt to list every command, or `help <command>` for details.

## Settings

Copy `.env.example` to `.env` and fill in your Webex bot token, room ID and NETCONF device details. `.env` is in `.gitignore`, so it is never committed.

## Project structure

```
main.py                   entry point
veriapi/
    models.py             shared data model (ApiRequest, ApiResult)
    cli.py                interactive prompt
    rest_client.py        sends REST requests
    parser.py             detects and decodes JSON / XML / text
    formatter.py          formats results for the terminal
    netconf_client.py     NETCONF queries to a network device
    webex.py              Webex Teams notifications
tests/                    unit tests (no internet needed)
Jenkinsfile               CI pipeline
jenkins/Dockerfile        Jenkins image with Python installed
```

## Running the tests

```
python -m unittest discover -v
```

## CI/CD

TODO (Emcel): how Jenkins is set up, how a commit triggers a build, and how results reach Webex.

## Backlog

TODO (Micah): features planned but not in this version.
