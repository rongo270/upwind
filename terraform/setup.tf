# setup.tf - what every other file here builds on:
#   which add-on Terraform uses to talk to AWS, which region, the tag put on EVERYTHING,
#   and the few shared settings (variables + ports).
#
# Sign-in: nothing here, on purpose. Terraform uses your `aws login` (short-lived, no keys on disk).
# No secrets and no account ID in any .tf file - this folder goes into git.
#
# How to run (from this folder):
#   terraform init      once: downloads the AWS add-on into .terraform/ (changes nothing in AWS)
#                       - again after an add-on is added here
#   terraform plan      shows what it WOULD build (changes nothing)
#   terraform apply     shows the plan, asks "yes", builds
#   terraform destroy   deletes everything built here, asks "yes"
#
# Used by:  every .tf file in this folder (var.project, var.region, local.app_port, local.database_port)
# Uses:     nothing

terraform {
  required_version = ">= 1.11" # 1.11+: "write-only" values (passwords never saved in the state file)

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.74" # any 6.x from 6.74 on, never 7 (a new main version can change things)
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.7" # makes the door key CloudFront shows the load balancer (https.tf) - runs on the Mac
    }
  }
}

provider "aws" {
  region = var.region

  # Every resource gets these tags. After `terraform destroy`, search the tag
  # Project = mail-detector in the AWS website (Resource Groups → Tag Editor): it must find nothing.
  default_tags {
    tags = {
      Project   = var.project
      ManagedBy = "terraform"
    }
  }
}

variable "region" {
  description = "The AWS region. Ron's AWS project is locked to Stockholm."
  type        = string
  default     = "eu-north-1"
}

variable "https_through_cloudfront" {
  description = "true = the site on https through CloudFront (https.tf); false = plain http straight to the load balancer."
  type        = bool
  # OFF for now: AWS refuses CloudFront on this account until it is verified ("Your account must be verified
  # before you can add new CloudFront resources" - a support case). After that: true here, then terraform apply
  # (no destroy needed). Or for one apply only: terraform apply -var https_through_cloudfront=true
  default = false
}

variable "project" {
  description = "The name on everything we build (every Name tag starts with it)."
  type        = string
  default     = "mail-detector"
}

locals {
  app_port      = 8000 # our app (uvicorn) listens here on each server - the same as on your Mac
  database_port = 5432 # PostgreSQL's normal port
}
