# our-aws-site.sh - WHERE our site is, and WHICH AWS region the test tools talk to.
# Read in (source) by the test tools - not run by itself.
#
#   find_our_website [address]   the address given, or the one `terraform apply` printed (terraform output
#                                website). Refuses any other site: the tools only ever test OUR load balancer
#                                (mail-detector-….eu-north-1.elb.amazonaws.com) or this Mac (localhost)
#   is_aws_site <address>        yes (exit 0) for our load balancer, no for this Mac - the AWS checks are skipped
#   require_aws_login            stops with "run aws login first" when the AWS command line isn't signed in
#   hide_account_number          (a filter) any 12-digit number → <account>, so the account ID never shows on
#                                screen or in a screenshot (it hides inside AWS's ARNs and error messages)
#
# Called by:  check-site.sh, break-it.sh, load-test.sh, check-destroyed.sh
# Uses:       terraform/ (terraform output -raw website)

PROJECT="mail-detector"                         # the name on everything we build (terraform/setup.tf: var.project)
export AWS_REGION="${AWS_REGION:-eu-north-1}"   # Stockholm (terraform/setup.tf: var.region)
export AWS_PAGER=""                             # the AWS command line prints straight out, never into "less"
TERRAFORM_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../terraform" && pwd)"

find_our_website() {
  local site="${1:-}"
  if [ -z "$site" ]; then
    site="$(cd "$TERRAFORM_DIR" && terraform output -raw website 2>/dev/null)" || site=""
  fi
  if [ -z "$site" ]; then
    echo "No website found: nothing is built (run 'terraform apply' in terraform/ first), or give the address." >&2
    return 1
  fi
  site="${site%/}"
  case "$site" in
    "http://$PROJECT-"*".$AWS_REGION.elb.amazonaws.com" | http://localhost:* | http://127.0.0.1:*)
      echo "$site" ;;
    *)
      echo "Refusing $site - these tools only test OUR site (our load balancer's address, or localhost)." >&2
      return 1 ;;
  esac
}

is_aws_site() {
  case "$1" in
    *.elb.amazonaws.com) return 0 ;;
    *) return 1 ;;
  esac
}

require_aws_login() {
  if ! aws sts get-caller-identity > /dev/null 2>&1; then
    echo "The AWS command line isn't signed in (or the sign-in ran out): run 'aws login' first." >&2
    exit 1
  fi
}

hide_account_number() {
  sed -E 's/[0-9]{12}/<account>/g'
}
