import logging

from mjooln.core import Config


def make_default_config():
    logging.basicConfig(level=logging.DEBUG)
    Config.create(force=True, touch=False)
    print(Config.to_dict())