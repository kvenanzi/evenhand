"""Allow `python -m evenhand`."""

import sys

from .cli import main

sys.exit(main())
