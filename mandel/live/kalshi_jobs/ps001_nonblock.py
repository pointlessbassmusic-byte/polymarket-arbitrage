"""
Starts ps001_job.nonblock, the second reading of PS-001 (T-947) without block prints. The reader calls job(reader, out_dir)
of the file it is given, and nonblock is not called job. It reads the files the first run stored and sends no request.
"""

import ps001_job


def job(reader, out_dir):
    return ps001_job.nonblock(None, out_dir)
