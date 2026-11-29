import os

from tests.env_names import APP_ENV_VARS

for _name in APP_ENV_VARS:
    os.environ.pop(_name, None)
