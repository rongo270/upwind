#!/bin/bash
# THE REFRESH COMMAND for the list of known bad sites (backend/domain_lists/):
#   ./dev/update-domain-lists.sh
# Downloads Phishing.Database (the bad list), tests it with Tranco + Cisco Umbrella's good hostnames (the
# real sites are left out), and writes ONE plain text file: backend/domain_lists/data/bad-domains.txt
# (~11 MB, in git) - and the list of known sites, backend/domain_lists/data/known-sites.txt (the top
# 100,000 - used only to trust a sender). Run it when you choose (e.g. the day before the demo), then commit the file (each refresh
# adds ~4 MB to git's history). The next "terraform apply" puts the new list into the box; on the Mac,
# restart the app (Mail Detector.app) to use it.
cd "$(dirname "$0")/.." || exit 1
./dev/setup-backend.sh > /dev/null || exit 1
cd backend && exec .venv/bin/python -m domain_lists.build_domain_list "$@"
