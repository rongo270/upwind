#!/bin/bash
# push-image.sh — builds our Docker box on the Mac and puts it on the ECR shelf.
# Terraform runs it by itself during `terraform apply` (container-registry.tf), only when the code changed.
# Needs: Docker Desktop open, and your `aws login`.
# Settings from Terraform: REGION, REPOSITORY, TAG (the box's name), IMAGE_URI (shelf address + name)
#
# Called by: container-registry.tf (terraform_data.app_image)
# Uses:      ../Dockerfile, ../.dockerignore

set -euo pipefail
cd "$(dirname "$0")/.."  # job/ — where the Dockerfile is

if aws ecr describe-images --region "$REGION" --repository-name "$REPOSITORY" \
     --image-ids imageTag="$TAG" >/dev/null 2>&1; then
  echo "The box $TAG is already on the shelf — nothing to do."
  exit 0
fi

if ! docker info >/dev/null 2>&1; then
  echo "Docker isn't running — open Docker Desktop, then run terraform apply again." >&2
  exit 1
fi

echo "Building the box $TAG …"
docker build --platform linux/arm64 -t "$IMAGE_URI" .   # ARM, like the t4g servers

echo "Logging Docker in to the shelf (a 12-hour pass, made from your aws login) …"
aws ecr get-login-password --region "$REGION" \
  | docker login --username AWS --password-stdin "${IMAGE_URI%%/*}"

echo "Uploading the box …"
docker push "$IMAGE_URI"
