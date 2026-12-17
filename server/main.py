lazy from importlib import metadata

lazy import uvicorn

lazy from api import setup
lazy from api.api import app
lazy from config.config import config
lazy from utils.log import output_log

if __name__ == "__main__":
    setup.set_up()
    output_log(f"Starting {config.app_name} API", "INFO")
    output_log(f"Version: {metadata.version('Peng-Agent')}", "INFO")
    uvicorn.run(
        app, host=config.host, port=config.port, log_level=config.log_level.lower()
    )
