"""Tests for the list of known bad sites (backend/domain_lists/): ONE plain text file, sorted, ONE line per
name, keep one (a name above covers the ones below), big real sites never bad, the lookup (the host + the names
above it, never past the owner), the grade (Very High / High), a missing or broken list, the readers of the
untrusted downloads, a failed download, the license notice, in git, and the speed.
Every test uses the tiny FAKE list from conftest.py - example domains only, nothing is downloaded
(only test_the_real_list_is_sorted_and_readable reads the real file, when it is there)."""

import io
import time
import urllib.error
import zipfile
from pathlib import Path

import pytest

import domain_lists.read_sources as read_sources
from cli.page_texts import page_texts
from conftest import FAKE_BAD_NAMES, FAKE_BUSY_HOSTS, FAKE_RANKS
from domain_lists.build_domain_list import MadeList, make_list, write_list_file
from domain_lists.download_sources import DownloadError, download, read_at_most
from domain_lists.look_up_domain import LIST_FILE, LoadedList, list_date, look_up, names_to_check
from domain_lists.read_sources import read_domain_lines, read_ranked_zip
from email_parsing.split_email import split_email

PROJECT = Path(__file__).parents[2]


def scan(links: list[str], sender: str = "a@example.com") -> dict:
    """A small HTML email with these links → the whole result."""
    body = "".join(f'<a href="{url}">click</a> ' for url in links)
    email = f"From: {sender}\nTo: customer@example.com\nSubject: hi\nContent-Type: text/html; charset=utf-8\n\n{body}"
    return split_email(email.encode())


def codes(risk: dict) -> set[str]:
    return {reason["code"] for reason in risk["reasons"]}


# ---------- ONE plain text file, ONE line per name ----------

def file_lines(path: Path) -> tuple[list[str], list[str]]:
    """→ (the header lines, the name lines)"""
    lines = path.read_text(encoding="ascii").splitlines()
    return [line for line in lines if line.startswith("#")], [line for line in lines if not line.startswith("#")]


def test_the_file_is_sorted_with_each_name_once(fake_domain_list):
    _header, lines = file_lines(fake_domain_list)
    names = [line.split()[0] for line in lines]
    assert names == sorted(set(names))                        # the phone-book search needs A to Z
    assert all(len(line.split()) in (1, 2) for line in lines)  # a name - maybe a rank


def made() -> MadeList:
    return make_list(FAKE_BAD_NAMES, FAKE_RANKS, FAKE_BUSY_HOSTS)


def test_only_a_softer_whole_site_keeps_its_rank(fake_domain_list):
    assert made().known == {"smallshop.example": 250_000}
    _header, lines = file_lines(fake_domain_list)
    assert "smallshop.example 250000" in lines
    assert "my-blog.midhost.example" in lines                 # one page under a known site: no rank
    assert "phish-login.example" in lines                     # a plain bad name: just the name


def test_real_sites_are_never_bad():
    result = made()
    assert result.dropped == {"a top site": ["bigsite.example"],                  # a top-100,000 site itself
                              "a brand's own": ["sites.google.com"],              # brands.json: Google's
                              "a busy real hostname": ["counter.busy-cdn.example"],   # Umbrella's top hostnames
                              "a top site's service": ["www.bigsite.example"]}
    assert not {"bigsite.example", "www.bigsite.example", "sites.google.com"} & result.names


def test_a_customers_page_on_a_big_platform_stays_bad():
    names = made().names
    assert {"my-page.freebuilder.example", "example-phish.github.io"} <= names   # the platform is famous,
    assert "github.io" not in names and "freebuilder.example" not in names      # the page isn't


def test_keep_one_a_name_above_covers_the_names_below_it():
    result = made()
    assert result.covered == ["deep.phish-login.example"]               # phish-login.example covers it
    assert "pay.smallshop.example" in result.names                      # under a softer site: kept


def test_a_name_left_out_by_keep_one_is_still_very_high():
    risk = scan(["https://deep.phish-login.example/login"])["links"][0]["risk"]
    assert risk["level"] == "veryHigh"
    reason = next(r for r in risk["reasons"] if r["code"] == "onBadList")
    assert reason["values"]["name"] == "phish-login[.]example"          # found through the name above


def test_a_page_under_a_softer_site_stays_very_high():
    risk = scan(["https://pay.smallshop.example/card"])["links"][0]["risk"]
    assert risk["level"] == "veryHigh" and "onBadList" in codes(risk)


def test_the_file_carries_the_date_and_the_license_notice(fake_domain_list):
    header = "\n".join(file_lines(fake_domain_list)[0])
    assert "# built on: 2026-11-27" in header
    assert "Phishing.Database" in header and "URLhaus" not in header
    assert "MIT License" in header and "Permission is hereby granted" in header   # MIT: the notice goes along


def test_a_half_written_list_never_replaces_the_old_one(tmp_path):
    path = tmp_path / "bad-domains.txt"
    path.write_bytes(b"the old list")
    broken = MadeList({"a.example", "ä.example"}, {}, {}, [])          # "ä" isn't ASCII
    with pytest.raises(UnicodeEncodeError):
        write_list_file(broken, "2026-11-27", "TEST", path)             # fails half way
    assert path.read_bytes() == b"the old list"
    assert list(tmp_path.iterdir()) == [path]                          # no leftover ".new" file


# ---------- the lookup ----------

def test_the_names_looked_up_stop_at_the_owner():
    assert names_to_check("Login.Secure.Account-Check.Example.") == [
        "login.secure.account-check.example", "secure.account-check.example", "account-check.example"]
    assert names_to_check("x.y.pages.dev") == ["x.y.pages.dev", "y.pages.dev"]    # never "pages.dev" itself
    assert names_to_check("192.0.2.10") == ["192.0.2.10"]
    assert names_to_check("") == []
    assert names_to_check("пример.рф") == []                       # the list holds only xn--… names


def test_a_name_above_the_host_counts():
    listing = look_up("www.secure.account-check.example")
    assert (listing.bad_name, listing.known_site_rank) == ("secure.account-check.example", None)


def test_a_name_below_a_listed_one_does_not_make_its_parent_bad():
    assert look_up("account-check.example") is None                 # only secure.account-check.example is listed
    assert look_up("other-user.github.io") is None                   # only example-phish.github.io is listed


def test_the_date_of_the_list():
    assert list_date() == "27/11/2026"


# ---------- the grade ----------

def test_a_link_on_the_list_is_very_high_by_itself():
    result = scan(["https://login.phish-login.example/verify"])
    risk = result["links"][0]["risk"]
    assert risk["level"] == "veryHigh"
    reason = next(r for r in risk["reasons"] if r["code"] == "onBadList")
    assert reason["values"] == {"name": "phish-login[.]example", "source": "Phishing.Database",
                                "date": "27/11/2026"}                     # the bad name is defanged
    assert result["verdict"]["level"] == "veryHigh"
    assert result["verdict"]["topReasons"][0]["code"] == "onBadList"     # the smoking gun comes first


def test_a_well_known_site_on_the_list_is_only_high():
    risk = scan(["https://smallshop.example/sale"])["links"][0]["risk"]
    assert risk["level"] == "high"
    reason = next(r for r in risk["reasons"] if r["code"] == "onBadListKnownSite")
    assert reason["values"]["rank"] == "250,000"


def test_a_well_known_sites_www_and_pages_under_it():
    risk = scan(["https://www.smallshop.example/sale"])["links"][0]["risk"]          # the whole site is listed
    assert risk["level"] == "high" and "onBadListKnownSite" in codes(risk)


@pytest.mark.parametrize("url", ["https://my-page.freebuilder.example/login",       # a big platform (#375)
                                 "https://my-blog.midhost.example/"])                # a smaller one (#300,000)
def test_one_page_under_a_known_site_is_very_high_not_softened(url):
    risk = scan([url])["links"][0]["risk"]
    assert risk["level"] == "veryHigh" and "onBadList" in codes(risk)


def test_an_ip_address_on_the_list_and_a_malware_host():
    result = scan(["http://192.0.2.10/run.sh", "https://malware-files.test/a"])
    assert [link["risk"]["level"] for link in result["links"]] == ["veryHigh", "veryHigh"]


def test_a_sender_on_the_list_is_very_high():
    result = scan(["https://www.example.com"], sender="Support <alerts@mail.phish-login.example>")
    sender = result["sender"]
    assert sender["level"] == "veryHigh"
    reason = next(r for r in sender["reasons"] if r["code"] == "onBadList")
    assert reason["about"] == "senderDomain"
    assert result["verdict"]["level"] == "veryHigh"


def test_normal_links_are_not_on_the_list():
    result = scan(["https://www.example.com/news", "https://bigsite.example/promo", "https://www.bigsite.example",
                   "https://sites.google.com/view/x", "https://counter.busy-cdn.example/pixel.gif",
                   "https://other-user.github.io", "https://other-page.freebuilder.example"])
    for link in result["links"]:
        assert not codes(link["risk"]) & {"onBadList", "onBadListKnownSite"}, link
    assert "badListMissing" not in {item["code"] for item in result["verdict"]["notChecked"]}


# ---------- no list / a broken list: the scan still works ----------

def test_without_the_list_the_grade_says_it_was_not_checked(tmp_path, monkeypatch):
    monkeypatch.setenv("DOMAIN_LIST_FILE", str(tmp_path / "missing.txt"))
    result = scan(["https://login.phish-login.example/verify"])
    assert result["links"][0]["risk"]["level"] != "veryHigh"
    assert "badListMissing" in {item["code"] for item in result["verdict"]["notChecked"]}


@pytest.mark.parametrize("text", [b"phish-login.example\n" * 100,                  # no header, no date
                                  b"# built on: 2026-11-27\nphish-login.example",   # half a line at the end
                                  b"# built on: 2026-11-27\n\xff\xfe.example\n"])    # not plain ASCII
def test_a_broken_list_is_like_no_list(tmp_path, monkeypatch, text):
    broken = tmp_path / "broken.txt"
    broken.write_bytes(text)
    monkeypatch.setenv("DOMAIN_LIST_FILE", str(broken))
    assert look_up("phish-login.example") is None
    assert list_date() is None


def test_pasted_text_without_links_does_not_mention_the_list(tmp_path, monkeypatch):
    monkeypatch.setenv("DOMAIN_LIST_FILE", str(tmp_path / "missing.txt"))
    result = split_email(b"Hello, see you tomorrow.")
    assert "badListMissing" not in {item["code"] for item in result["verdict"]["notChecked"]}


# ---------- reading the downloads (untrusted text) ----------

def test_bad_lines_in_a_downloaded_list_are_skipped():
    data = "# a comment\nLogin.Evil.Example.\nevil.example\nnot a domain\n<script>\n*.wild.example\n\nпример.рф\n"
    names, skipped = read_domain_lines(data.encode())
    assert names == {"login.evil.example", "evil.example", "xn--e1afmkfd.xn--p1ai"}
    assert skipped == 3


def tranco_zip(text: str) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("top-1m.csv", text)
    return buffer.getvalue()


def test_tranco_ranks_are_read_and_bad_lines_skipped():
    ranks, skipped = read_ranked_zip(tranco_zip("1,google.example\n2,bad line\n3,Shop.Example\n"))
    assert ranks == {"google.example": 1, "shop.example": 3}
    assert skipped == 1


def test_a_too_big_file_inside_the_zip_is_refused(monkeypatch):
    monkeypatch.setattr(read_sources, "MAX_LIST_UNPACKED_BYTES", 10)
    with pytest.raises(ValueError):
        read_ranked_zip(tranco_zip("1,google.example\n" * 10))


def test_a_too_big_download_is_refused():
    with pytest.raises(DownloadError):
        read_at_most(io.BytesIO(b"x" * 100), 10)


def test_a_failed_download_says_why_and_nothing_is_written(monkeypatch):
    def refuse(request, timeout):
        raise urllib.error.HTTPError(request.full_url, 404, "Not Found", {}, None)

    monkeypatch.setattr("urllib.request.urlopen", refuse)
    with pytest.raises(DownloadError) as error:
        download("https://lists.example/top-1m.csv.zip")
    assert str(error.value) == "the server answered 404"


# ---------- texts, git, the box, speed ----------

@pytest.mark.parametrize("language", ["en", "he"])
def test_every_new_text_exists_in_both_languages(language):
    texts = page_texts(language)
    for key in ("reasonOnBadList", "reasonOnBadListKnownSite", "notCheckedBadListMissing"):
        assert texts.get(key), (language, key)


def test_the_list_goes_into_git_and_into_the_box():
    assert "domain_lists" not in (PROJECT / ".gitignore").read_text()               # in git
    assert "domain_lists" not in (PROJECT / ".dockerignore").read_text()           # backend/ goes in - so does it
    assert "domain_lists" not in (PROJECT / "terraform" / "container-registry.tf").read_text()   # in the box's name


def test_the_real_list_is_sorted_and_readable():
    if not LIST_FILE.is_file():
        pytest.skip("no real list yet - ./dev/update-domain-lists.sh")
    text = LIST_FILE.read_bytes()
    bad_list = LoadedList(text)                                  # it loads: a date, whole lines, plain ASCII
    names = [bad_list.name_at(number) for number in range(bad_list.count)]
    assert names == sorted(set(names))                           # A to Z, each name once - or lookups miss
    assert b"MIT License" in text


def test_a_lookup_is_fast():
    started = time.perf_counter()
    for number in range(2000):
        look_up(f"www.login.site{number}.example")
    assert time.perf_counter() - started < 1.0


# ---------- the list of KNOWN sites (28/11/2026): used only to trust a sender, never to call something bad ----------

from domain_lists.build_known_sites import KNOWN_TOP, known_site_names, write_known_sites   # noqa: E402
from domain_lists.known_sites import KNOWN_SITES_FILE, is_known_site, read_known_sites       # noqa: E402
from risk_common.owner_domain import owner_parts                                             # noqa: E402


def test_known_sites_are_the_registrable_names_of_the_top_ones():
    ranks = {"bigshop.example": 10, "www.bigshop.example": 11, "tiny.example": KNOWN_TOP + 1, "co.uk": 5}
    assert known_site_names(ranks) == ["bigshop.example"]      # not a www. host, not a famous ending, not the tail


def test_the_known_sites_file_is_written_whole_and_read_back(tmp_path):
    path = tmp_path / "known-sites.txt"
    write_known_sites(["a.example", "b.example"], "2026-11-28", "TEST", path)
    assert path.read_text().splitlines()[-2:] == ["a.example", "b.example"]
    known = read_known_sites(path)
    assert known.find("a.example") is not None and known.find("b.example") is not None
    assert known.find("c.example") is None
    assert read_known_sites(tmp_path / "missing.txt") is None             # no file: nothing is known, no crash


@pytest.mark.parametrize("host, known", [
    ("id.atlassian.com", True), ("www.google.com", True), ("leumi.co.il", True),
    ("secure-docs-hub.example", False),
    ("sso-portal-3381.azurewebsites.net", False),       # a customer's page on a famous platform stays unknown
])
def test_is_known_site(host, known):
    if not KNOWN_SITES_FILE.is_file():
        pytest.skip("no list of known sites yet - ./dev/update-domain-lists.sh")
    assert is_known_site(owner_parts(host)) is known


def test_the_known_sites_list_goes_into_git_and_into_the_box_and_is_sorted():
    assert "known-sites" not in (PROJECT / ".gitignore").read_text()
    assert "known-sites" not in (PROJECT / ".dockerignore").read_text()
    if KNOWN_SITES_FILE.is_file():
        names = [line for line in KNOWN_SITES_FILE.read_text("ascii").splitlines() if not line.startswith("#")]
        assert names == sorted(set(names)) and len(names) > 50_000
