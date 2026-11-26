# servers.tf — the 2 SERVERS (EC2) that run our Docker box, kept alive by an Auto Scaling group.
#
#   The launch template = the "job description" every server is made from: Amazon Linux 2023 (ARM),
#   t4g.micro, the badge (server-permissions.tf), the servers' guard (security-groups.tf), no public
#   address, an encrypted disk, and the first-day checklist (server-startup.sh).
#   The Auto Scaling group = the "agency": ALWAYS 2 servers, one in each private subnet (zone a, zone b).
#   If one dies, AWS makes a new one by itself. When the job description changes (new code = a new box,
#   or a new Amazon Linux), `terraform apply` replaces the servers ONE AT A TIME — one keeps working.
#
# Cost: about $0.45 a day for the 2 servers.
# Used by:  later load-balancer.tf (the Auto Scaling group joins the load balancer), monitoring.tf
# Uses:     server-startup.sh, server-permissions.tf, security-groups.tf, network.tf, database.tf,
#           container-registry.tf, setup.tf

# The newest Amazon Linux 2023 for ARM servers — AWS keeps its ID in this public setting.
data "aws_ssm_parameter" "amazon_linux" {
  name = "/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-arm64"
}

resource "aws_launch_template" "servers" {
  name                   = "${var.project}-servers"
  description            = "The job description of every Mail Detector server"
  image_id               = data.aws_ssm_parameter.amazon_linux.insecure_value # a public ID, not a secret
  instance_type          = "t4g.micro"                                        # the smallest ARM server: 2 CPUs, 1 GB
  update_default_version = true

  iam_instance_profile {
    name = aws_iam_instance_profile.servers.name # the badge
  }

  vpc_security_group_ids = [aws_security_group.servers.id] # the guard: only the load balancer gets in

  # The badge's pickup point inside the server (the "metadata service"):
  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required" # only the safe kind of request (IMDSv2) — blocks a known trick
    http_put_response_hop_limit = 1          # answers go ONE step only: the server itself, NOT the box
  }                                          # → the app's box can never use the badge

  block_device_mappings {
    device_name = "/dev/xvda"
    ebs {
      volume_size           = 8 # GB — the system + Docker + our box
      volume_type           = "gp3"
      encrypted             = true
      delete_on_termination = true # the disk goes with the server — no paid leftovers
    }
  }

  user_data = base64encode(templatefile("${path.module}/server-startup.sh", { # → server-startup.sh
    region          = var.region
    image_uri       = local.image_uri
    database_host   = aws_db_instance.main.address
    database_port   = local.database_port
    database_name   = local.database_name
    main_secret_arn = aws_db_instance.main.master_user_secret[0].secret_arn
    app_secret_arn  = aws_secretsmanager_secret.app_user.arn
    app_port        = local.app_port
  }))

  # Tags for the servers and their disks (the Auto Scaling group makes them, so they need their own).
  tag_specifications {
    resource_type = "instance"
    tags          = { Name = "${var.project}-server", Project = var.project, ManagedBy = "terraform" }
  }
  tag_specifications {
    resource_type = "volume"
    tags          = { Name = "${var.project}-server-disk", Project = var.project, ManagedBy = "terraform" }
  }

  tags = { Name = "${var.project}-servers" }
}

resource "aws_autoscaling_group" "servers" {
  name                = "${var.project}-servers"
  min_size            = 2
  max_size            = 2
  desired_capacity    = 2
  vpc_zone_identifier = aws_subnet.private[*].id # one server per private subnet: zone a + zone b

  launch_template {
    id      = aws_launch_template.servers.id
    version = aws_launch_template.servers.latest_version
  }

  # Is a server healthy? For now: is the machine running. Step 6: "does the app answer the load balancer".
  health_check_type         = "EC2"
  health_check_grace_period = 300 # seconds a new server gets to start before it's judged

  # A new job description → replace the servers one at a time (at least half = 1 server always up).
  instance_refresh {
    strategy = "Rolling"
    preferences {
      min_healthy_percentage = 50
      instance_warmup        = 180 # seconds to wait for a new server before replacing the next one
    }
  }

  force_delete = true # destroy doesn't wait for the servers to stop politely

  # If a launch fails for a moment, AWS tries again by itself — so Terraform keeps waiting (up to 10 minutes)
  # instead of giving up at the first failure. (It happened once: AWS's own Auto Scaling helper role was made
  # 5 seconds before the first launch and wasn't ready yet; the second try a minute later worked.)
  ignore_failed_scaling_activities = true

  # The Auto Scaling group itself doesn't get the provider's default tags — so here.
  tag {
    key                 = "Project"
    value               = var.project
    propagate_at_launch = false # the servers get theirs from the launch template
  }
  tag {
    key                 = "ManagedBy"
    value               = "terraform"
    propagate_at_launch = false
  }

  # The box must be on the shelf, and the badge's list ready, before the first server starts.
  depends_on = [terraform_data.app_image, aws_iam_role_policy.servers, aws_iam_role_policy_attachment.session_manager]
}
