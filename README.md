# VeriAPI

An interactive command-line tool for testing REST APIs, built by **Team Veritas** for the IT26210 (DEVASC) Alternative Assessment.

Demo build fot the Team Veritas final video.

Type a request at the prompt and VeriAPI sends it over HTTPS, works out whether the answer is JSON, XML or plain text, and prints a clear, colour-coded result. You can test responses with `expect` checks, save requests, read a network device's interfaces over **NETCONF**, and post test reports to a **Webex Teams** space. A **Jenkins** pipeline runs all unit tests on every commit and reports the result to Webex.

## Team

| Member | Scrum role | Technical role | Files |
|---|---|---|---|
| Micah Ellaine G. Estabillo | Scrum Leader | REST request engine, response parsing | `rest_client.py`, `parser.py` |
| Realeen A. Bravo | Recorder, QA | NETCONF integration, unit tests, documentation | `netconf_client.py`, `tests/` |
| Emcel Jules V. Gadut | Developer | CLI, output formatting, checks, Jenkins CI/CD, Webex | `cli.py`, `checks.py`, `formatter.py`, `webex.py`, `Jenkinsfile` |

## Features

- **Any REST method:** GET, POST, PUT, PATCH and DELETE, with custom headers and JSON bodies
- **Smart parsing:** detects JSON, XML or text from the `Content-Type` header (or the body itself) and pretty-prints it with syntax highlighting
- **Clear output:** status code coloured by class (2xx green, 4xx yellow, 5xx red), response time, size and format
- **Security:** warns when a URL is not HTTPS; secrets live only in a git-ignored `.env` file
- **Response checks:** `expect status 200`, `expect json.login == "octocat"`, `expect time < 500` and more, with PASS/FAIL results
- **Friendly errors:** timeouts, unreachable hosts, bad certificates, invalid URLs and invalid JSON never crash the prompt
- **History, save/run and export** of requests and results
- **NETCONF:** reads hostname and interfaces from a Cisco IOS XE device (YANG: `ietf-interfaces`, `ietf-ip`, `Cisco-IOS-XE-native`)
- **Webex Teams:** `send-report` posts a session summary; Jenkins posts every build result
- **One-shot mode** for scripts and CI, with meaningful exit codes

## Quick start

```
git clone https://github.com/<owner>/VeriAPI.git
cd VeriAPI
python -m venv .venv
.venv\Scripts\activate          # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env          # then fill in your own values (macOS/Linux: cp)
python main.py
```

## Using the prompt

```
veriapi> GET https://api.github.com/users/octocat
veriapi> expect status 200
veriapi> expect json.login == "octocat"
veriapi> POST https://jsonplaceholder.typicode.com/posts {"title": "hello", "userId": 1}
veriapi> expect status 201
veriapi> GET https://httpbin.org/xml
veriapi> header Accept application/json
veriapi> show headers on
veriapi> save octocat
veriapi> run octocat
veriapi> history
veriapi> netconf
veriapi> send-report
veriapi> exit
```

| Command | What it does |
|---|---|
| `GET/POST/PUT/PATCH/DELETE <url> [json]` | Send a request (lower case works too) |
| `expect <check>` | Test the last response (see below) |
| `header <Name> <value>` / `header remove <Name>` / `header clear` | Headers sent with every request |
| `show headers on\|off` | Show response headers |
| `timeout <seconds>` | How long to wait (default 10) |
| `history` | Table of all requests this session |
| `save <name>` / `run <name>` / `run` | Save, repeat and list requests |
| `export <file.json>` | Save a summary of the results |
| `netconf` | Device hostname and interfaces over NETCONF |
| `send-report` | Post a session summary to Webex |
| `help [command]`, `clear`, `exit` | Help, clear screen, quit |

**Checks** (`expect ...`): subjects `status`, `time` (ms), `body`, `header <Name>`, `json.<path>` (lists use numbers, e.g. `json.items.0.id`); operators `==  !=  <  <=  >  >=  contains  exists`.

## One-shot mode

```
python main.py GET https://api.github.com/users/octocat --expect "status 200" --expect "json.login == \"octocat\""
python main.py POST https://jsonplaceholder.typicode.com/posts --data "{\"title\": \"hi\"}" -H "Accept: application/json"
```

Exit codes: `0` success and all checks passed, `1` request failed or a check failed, `2` invalid input.

## Settings (`.env`)

| Variable | Used for |
|---|---|
| `WEBEX_BOT_TOKEN`, `WEBEX_ROOM_ID` | Webex bot token and the ID of the team space |
| `NETCONF_HOST`, `NETCONF_PORT`, `NETCONF_USER`, `NETCONF_PASSWORD` | The IOS XE device (DEVASC CSR1000v VM or Cisco DevNet sandbox) |

`.env` is in `.gitignore`, so tokens and passwords are never committed.

## Project structure

```
main.py                   entry point
veriapi/
    models.py             shared data model (ApiRequest, ApiResult, CheckOutcome)
    rest_client.py        sends REST requests, turns network problems into messages
    parser.py             detects and decodes JSON / XML / text
    checks.py             the `expect` checks
    formatter.py          everything printed on screen (rich)
    cli.py                interactive prompt and one-shot mode
    netconf_client.py     NETCONF queries to an IOS XE device (ncclient)
    webex.py              Webex Teams messages
tests/                    unit tests; every network call is mocked
Jenkinsfile               CI pipeline
jenkins/Dockerfile        Jenkins image with Python installed
```

## Running the tests

```
python -m unittest discover -v
```

All tests mock the network, NETCONF device and Webex, so they run in under a second with no internet.

## CI/CD with Jenkins

1. Build and start Jenkins (Docker Desktop must be running):
   ```
   docker build -t veriapi-jenkins jenkins
   docker run -d --name jenkins -p 8080:8080 -v jenkins_home:/var/jenkins_home veriapi-jenkins
   docker exec jenkins cat /var/jenkins_home/secrets/initialAdminPassword
   ```
2. Open http://localhost:8080, install the suggested plugins and create a user.
3. Add two **Secret text** credentials: `webex-bot-token` and `webex-room-id`.
4. **New Item → Pipeline**, definition **Pipeline script from SCM**, Git URL of this repo, branch specifier `**` (every branch), script path `Jenkinsfile`. Click **Build Now** once.

The pipeline checks GitHub every minute. On each new commit, on any branch, it installs the project, runs all unit tests (published as a JUnit report; a failing test fails the build), runs a live HTTPS smoke test, and posts the result to the Webex space.

## Backlog

- Environment variables inside requests (e.g. `{{base_url}}`)
- Authentication helpers (Bearer token, Basic auth, API keys)
- Run a whole saved collection with one command
- NETCONF `edit-config` to change an interface description
- GitHub webhook trigger instead of polling
