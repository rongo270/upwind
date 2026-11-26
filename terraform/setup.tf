# setup.tf - what every other file here builds on:
#   which add-on Terraform uses to talk to AWS, which region, the tag put on EVERYTHING,
#   and the few shared settings (variables + ports).
#
# Sign-in: nothing here, on purpose. Terraform uses your `aws login` (short-lived, no keys on disk).
# No secrets and no account ID in any .tf file - this folder goes into git.
#
# How to run (from this folder):
#   terraform init      once: downloads the add-ons (AWS + archive) into .terraform/ (changes nothing in AWS)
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
    # Makes a .zip on the Mac: the outside robot's script (monitoring-outside-check.tf). Nothing in AWS.
    archive = {
      source  = "hashicorp/archive"
      version = "~> 2.7"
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

variable "project" {
  description = "The name on everything we build (every Name tag starts with it)."
  type        = string
  default     = "mail-detector"
}

locals {
  app_port      = 8000 # our app (uvicorn) listens here on each server - the same as on your Mac
  database_port = 5432 # PostgreSQL's normal port
}
