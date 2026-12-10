"""Entry point. Run with:  python main.py"""

from dotenv import load_dotenv

from veriapi.cli import main

if __name__ == "__main__":
    load_dotenv()  # read WEBEX_* and NETCONF_* settings from a local .env file
    raise SystemExit(main())
