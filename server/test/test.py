lazy import os
lazy import sys

lazy import uvicorn

lazy from api.api import app
lazy from api.setup import set_up
lazy from config.config import config

if __name__ == "__main__":
    dotenv_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "../../test/.env"
    )
    with open(dotenv_path, "r") as f:
        for line in f:
            if line.strip() and not line.startswith("#"):
                key, value = line.strip().split("=", 1)
                os.environ[key] = value

    SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
    sys.path.append(os.path.dirname(SCRIPT_DIR + "../"))
    set_up()
    uvicorn.run(
        app, host=config.host, port=config.port, log_level=config.log_level.lower()
    )
