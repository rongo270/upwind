# https.tf - THE HTTPS DOOR (CloudFront): the site's address with the lock in the browser, for free.
#
#   browser ──https──► CloudFront ──http :80 + the door key──► the load balancer ──8000──► the servers
#
#   Why: browsers now warn before opening a plain-http site, and a Gmail add-on needs https. https needs a
#   certificate, and a certificate needs a domain we'd have to buy - CloudFront brings its own address WITH a
#   free certificate (dxxxxxxxxxxxxx.cloudfront.net). Someone who types http:// is sent on to https://.
#
#   Only OUR CloudFront may use the load balancer - two locks:
#     1. the load balancer's guard lets in only CloudFront's addresses (security-groups.tf; AWS keeps the list)
#     2. our CloudFront adds a secret header (the "door key") to every visit, and the load balancer passes on
#        only visits that carry it (load-balancer.tf). Someone else's CloudFront comes from the same addresses,
#        but doesn't know the key → 403.
#   The key is made on the Mac (random) and lives only in Terraform's notebook (the state - not in git) and in
#   CloudFront's settings. It isn't a password to any data: it only proves "this visit came through our door".
#
#   Nothing is kept (no cache): every visit goes on to our servers - the answers are per browser (the cookie,
#   History) and scans are POSTs. Error answers aren't kept either (by default CloudFront would keep a 503
#   for 10 seconds - e.g. while a server is being replaced).
#   What CloudFront passes on: every header, cookie and ?… of the visit, plus its own notes. The servers
#   believe its "X-Forwarded-For" (the visitor's real address) because they trust CloudFront's addresses
#   (servers.tf: believed_forwarders), and the cookie's "Secure" lock reads its "CloudFront-Forwarded-Proto"
#   (backend/visitor/visitor_cookie.py).
#
# THE SWITCH: var.https_through_cloudfront (setup.tf). Off = no CloudFront, no door key: the load balancer
# takes plain http from anyone (security-groups.tf, load-balancer.tf), and the website is its own address.
# It is OFF for now: AWS refuses CloudFront on this account until it is verified (a support case).
#
# Takes ~3-5 minutes to create and ~5-15 to delete (it is switched off everywhere first) - terraform waits.
# Cost: $0 - CloudFront's always-free part covers 1 TB and 10 million visits a month.
#
# Used by:  outputs.tf (the website), load-balancer.tf (the door key), security-groups.tf + servers.tf
#           (CloudFront's addresses), ../dev/check-site.sh + ../dev/check-destroyed.sh (look for it)
# Uses:     load-balancer.tf (our load balancer = where CloudFront sends the visits), setup.tf (var.project,
#           var.https_through_cloudfront)

# CloudFront's official list of the addresses it uses to reach websites (AWS keeps it up to date).
data "aws_ec2_managed_prefix_list" "cloudfront" {
  name = "com.amazonaws.global.cloudfront.origin-facing"
}

# AWS's two ready-made CloudFront settings we use: keep nothing, pass everything on.
data "aws_cloudfront_cache_policy" "keep_nothing" {
  name = "Managed-CachingDisabled"
}

data "aws_cloudfront_origin_request_policy" "pass_everything_on" {
  name = "Managed-AllViewerAndCloudFrontHeaders-2022-06" # every header, cookie and ?… + CloudFront's own notes
}

# The door key: 40 random letters and digits, made once (the same on every apply until destroy).
resource "random_password" "door_key" {
  count   = var.https_through_cloudfront ? 1 : 0
  length  = 40
  special = false # letters and digits only: the load balancer's rule reads * and ? as wildcards
}

locals {
  door_key_header = "X-Origin-Verify" # the header's name (AWS's usual name for it)

  # Every error code CloudFront would otherwise keep for 10 seconds - kept for 0.
  error_codes_never_kept = [400, 403, 404, 405, 414, 416, 500, 501, 502, 503, 504]
}

resource "aws_cloudfront_distribution" "main" {
  count           = var.https_through_cloudfront ? 1 : 0
  comment         = var.project # its name in the AWS website (check-destroyed.sh looks for it)
  enabled         = true
  is_ipv6_enabled = true
  http_version    = "http2and3"
  price_class     = "PriceClass_All" # every CloudFront location - the free part covers all of them

  origin {
    origin_id   = "load-balancer"
    domain_name = aws_lb.main.dns_name

    custom_origin_config {
      origin_protocol_policy = "http-only" # to the load balancer: port 80 (it has no certificate - no domain)
      http_port              = 80
      https_port             = 443         # required by AWS, unused (http-only)
      origin_ssl_protocols   = ["TLSv1.2"] # required by AWS, unused (http-only)
    }

    custom_header {
      name  = local.door_key_header
      value = random_password.door_key[0].result
    }
  }

  default_cache_behavior {
    target_origin_id         = "load-balancer"
    viewer_protocol_policy   = "redirect-to-https"                                          # http:// → https:// (301)
    allowed_methods          = ["GET", "HEAD", "OPTIONS", "PUT", "POST", "PATCH", "DELETE"] # scans = POST, History = DELETE
    cached_methods           = ["GET", "HEAD"]                                              # required by AWS - nothing is kept anyway
    cache_policy_id          = data.aws_cloudfront_cache_policy.keep_nothing.id
    origin_request_policy_id = data.aws_cloudfront_origin_request_policy.pass_everything_on.id
  }

  dynamic "custom_error_response" {
    for_each = local.error_codes_never_kept
    content {
      error_code            = custom_error_response.value
      error_caching_min_ttl = 0
    }
  }

  restrictions {
    geo_restriction {
      restriction_type = "none" # open to every country
    }
  }

  viewer_certificate {
    cloudfront_default_certificate = true # the free certificate for *.cloudfront.net
  }

  tags = { Name = "${var.project}-https" }
}
