from mandel.cli import main
import os
import sys

if os.environ.get("MANDEL_FETCH_LOG"):         # a capture step: note what this process is refused (mandel.data.fetchlog)
    from mandel.data import fetchlog
    fetchlog.install()
sys.exit(main())
