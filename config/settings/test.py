import os

from .dev import *

DEBUG = False
if os.getenv("POSTGRES_HOST"):
    from .postgres import DATABASES as DATABASES
