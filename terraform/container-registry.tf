# container-registry.tf - the SHELF (ECR) for our Docker box, and putting the box on it.
#
#   Every box gets a name (a "tag") that is a fingerprint of everything that goes INTO it (Dockerfile,
#   backend/, frontend/, the story's pages). Same code → same name → nothing to do. Changed code → a new name → during
#   `terraform apply` the new box is built on your Mac and uploaded (push-image.sh), and the servers
#   are replaced one at a time (servers.tf).
#   A name can never be reused for a different box (IMMUTABLE): a name always means exactly one box.
#
# Cost: a few cents a month (we keep only the last 5 boxes). `terraform destroy` deletes the shelf AND the boxes.
#
# Used by:  servers.tf (the box's full name: local.image_uri), server-permissions.tf (the shelf)
# Uses:     push-image.sh, ../Dockerfile, ../backend/, ../frontend/, ../00 - HOW I BUILT IT/,
#           setup.tf (var.project, var.region)

resource "aws_ecr_repository" "app" {
  name                 = var.project
  image_tag_mutability = "IMMUTABLE" # a name can't be moved to another box
  force_delete         = true        # destroy deletes the shelf even with boxes on it

  image_scanning_configuration {
    scan_on_push = true # every new box is checked for known security holes (free) - see it in the ECR page
  }

  encryption_configuration {
    encryption_type = "AES256" # the boxes are stored encrypted
  }

  tags = { Name = var.project }
}

# Keep only the last 5 boxes - older ones are deleted by AWS (saves storage).
resource "aws_ecr_lifecycle_policy" "app" {
  repository = aws_ecr_repository.app.name

  policy = jsonencode({
    rules = [{
      rulePriority = 1
      description  = "Keep only the last 5 boxes"
      selection    = { tagStatus = "any", countType = "imageCountMoreThan", countNumber = 5 }
      action       = { type = "expire" }
    }]
  })
}

locals {
  # Every file that goes into the box (the same list as ../.dockerignore lets in - never fewer).
  app_files = concat(
    ["Dockerfile", ".dockerignore"],
    [for f in fileset("${path.module}/..", "backend/**") : f
    if !can(regex("^backend/(\\.venv|tests|\\.pytest_cache)/|__pycache__|\\.log$|\\.DS_Store$", f))],
    [for f in fileset("${path.module}/..", "frontend/**") : f if !can(regex("\\.DS_Store$", f))],
    [for f in fileset("${path.module}/..", "00 - HOW I BUILT IT/**") : f if !can(regex("\\.DS_Store$", f))],
  )

  # The box's name = the first 16 letters of a fingerprint of every file's name + content.
  image_tag = substr(sha256(join("\n", [for f in local.app_files : "${f} ${filesha256("${path.module}/../${f}")}"])), 0, 16)
  image_uri = "${aws_ecr_repository.app.repository_url}:${local.image_tag}"
}

# Builds the box and uploads it - on YOUR Mac, during `terraform apply`, only when its name changed.
# (Docker Desktop must be open.)
resource "terraform_data" "app_image" {
  triggers_replace = [local.image_uri]

  provisioner "local-exec" {
    command = "${path.module}/push-image.sh" # → push-image.sh
    environment = {
      REGION     = var.region
      REPOSITORY = aws_ecr_repository.app.name
      TAG        = local.image_tag
      IMAGE_URI  = local.image_uri
    }
  }
}
