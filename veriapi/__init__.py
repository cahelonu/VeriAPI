"""VeriAPI: an interactive command-line tool for testing REST APIs.

Modules and owners:
    models.py          shared data model             - everyone
    rest_client.py     REST request engine           - Micah
    parser.py          JSON / XML / text parsing     - Micah
    netconf_client.py  NETCONF device queries        - Realeen
    cli.py             interactive prompt            - Emcel
    checks.py          `expect` response checks      - Emcel
    formatter.py       terminal output (rich)        - Emcel
    webex.py           Webex Teams notifications     - Emcel
    tests/             unit tests                    - Realeen
"""

__version__ = "1.0.0"
