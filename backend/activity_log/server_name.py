"""This server's name - written on every log line and activity row.

On AWS there are two servers (EC2s) behind the load balancer; the name shows which one did the work.
It is the SERVER_NAME setting if there is one, otherwise the machine's own name
(on EC2 that looks like ip-10-0-1-23).

Called by:  activity_log/json_log_format.py, activity_log/record_action.py
"""

import os
import socket

SERVER_NAME = os.environ.get("SERVER_NAME") or socket.gethostname()
