"""Entry point.

    python main.py                                  interactive prompt
    python main.py GET <url> --expect "status 200"  one request, then exit
    python main.py --help                           one-shot options
"""

import sys

from dotenv import load_dotenv

from veriapi.cli import main

if __name__ == "__main__":
    load_dotenv()  # read WEBEX_* and NETCONF_* settings from a local .env file
    raise SystemExit(main(sys.argv[1:]))
