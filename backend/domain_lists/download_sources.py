"""Downloads the three lists - only when Ron runs the refresh command (never while the app runs).

  SOURCES                      what is downloaded, from where, and under which license
  BAD_LIST_NAME                the bad list's name - every reason names it ("Phishing.Database")
  PHISHING_DATABASE_LICENSE    its MIT notice - it must travel with the list, so it is at the top of the file
  download_source(source)      → the file's bytes   (refuses files bigger than MAX_LIST_DOWNLOAD_BYTES)

  Phishing.Database  THE BAD LIST: known phishing domains that are STILL ACTIVE         MIT license
                     (checked every hour)
  Tranco             THE GOOD LIST: the 1 million most visited sites (a 30-day         research list - its
                     average of 5 rankings) - top sites, their www./mail. …,           sources include
                     the softer sites' ranks                                           CC BY-NC data: fine
                                                                                       for this non-profit
                                                                                       project
  Cisco Umbrella     the 1 million most used HOSTNAMES (mc.yandex.ru, p.liadm.com …)  free of charge
                     - only its GOOD HOSTNAMES are used: a busy real hostname is never "bad"
The good lists are used only during the refresh, then thrown away (only the softer sites' ranks stay).
Not used (Ron's choice, 27/11/2026): URLhaus - malware hosts, needs a secret abuse.ch key - and OpenPhish's
free feed, whose terms allow personal use only (no "detection", nothing given to anyone else).
Downloaded files are only ever READ as text here - never opened, run or saved.

Called by:  build_domain_list.py, bad_list_findings.py (BAD_LIST_NAME)
Uses:       ../email_parsing/limits.py
"""

import urllib.error
import urllib.request
from dataclasses import dataclass

from email_parsing.limits import LIST_DOWNLOAD_TIMEOUT_SECONDS, MAX_LIST_DOWNLOAD_BYTES

USER_AGENT = "mail-detector-list-refresh"   # a plain name - nothing about Ron
CHUNK_BYTES = 1024 * 1024
BAD_LIST_NAME = "Phishing.Database"


@dataclass(frozen=True)
class Source:
    name: str
    url: str
    kind: str             # "bad" (the bad list) · "ranks" (well-known sites) · "busy" (busy hostnames - the filter)


SOURCES = [
    Source(BAD_LIST_NAME,
           "https://raw.githubusercontent.com/Phishing-Database/Phishing.Database/master/phishing-domains-ACTIVE.txt",
           "bad"),
    Source("Tranco", "https://tranco-list.eu/top-1m.csv.zip", "ranks"),
    Source("Cisco Umbrella", "https://s3-us-west-1.amazonaws.com/umbrella-static/top-1m.csv.zip", "busy"),
]
TRANCO_ID_URL = "https://tranco-list.eu/top-1m-id"   # the list's ID - Tranco asks to name it when using the list

# Copied from https://github.com/Phishing-Database/Phishing.Database/blob/master/LICENSE (27/11/2026)
PHISHING_DATABASE_LICENSE = """\
MIT License

Copyright (c) 2018-2025 Mitchell Krog - github.com/mitchellkrogza
Copyright (c) 2018-2025 Nissar Chababy - github.com/funilrys
Copyright (c) 2018-2025 Phishing.Database Contributors - github.com/Phishing-Database

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE."""


class DownloadError(Exception):
    """A download failed - a short, plain message (the server's answer code, or "couldn't connect")."""


def download_source(source: Source) -> bytes:
    return download(source.url)


def download(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=LIST_DOWNLOAD_TIMEOUT_SECONDS) as answer:
            return read_at_most(answer, MAX_LIST_DOWNLOAD_BYTES)
    except urllib.error.HTTPError as error:
        raise DownloadError(f"the server answered {error.code}") from None
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise DownloadError(f"couldn't connect ({type(error).__name__})") from None


def read_at_most(answer, most: int) -> bytes:
    data = bytearray()
    while chunk := answer.read(CHUNK_BYTES):
        data += chunk
        if len(data) > most:
            raise DownloadError(f"the file is bigger than {most // (1024 * 1024)} MB - refused")
    return bytes(data)
