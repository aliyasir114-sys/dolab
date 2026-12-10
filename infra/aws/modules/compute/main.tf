locals {
  api_secrets = [
    for name, arn in var.api_secret_arns : {
      name      = name
      valueFrom = arn
    }
  ]
  scheduler_secrets = [
    for name, arn in var.scheduler_secret_arns : {
      name      = name
      valueFrom = arn
    }
  ]
  api_jobs_secrets = [
    for name, arn in var.api_jobs_secret_arns : {
      name      = name
      valueFrom = arn
    }
  ]
}

resource "aws_ecs_cluster" "this" {
  name = "${var.prefix}-cluster"
}

resource "aws_cloudwatch_log_group" "service" {
  for_each = toset(["api", "web", "scheduler", "api-jobs"])

  name              = "/dolab/${var.run_mode}/${each.value}"
  retention_in_days = 30
}

resource "aws_lb" "this" {
  name               = substr("${var.prefix}-alb", 0, 32)
  internal           = false
  load_balancer_type = "application"
  subnets            = var.public_subnet_ids
  security_groups    = [var.load_balancer_security_group_id]
}

resource "aws_lb_target_group" "api" {
  name        = substr("${var.prefix}-api", 0, 32)
  port        = 8000
  protocol    = "HTTP"
  target_type = "ip"
  vpc_id      = var.vpc_id

  health_check {
    enabled             = true
    path                = "/health"
    healthy_threshold   = 2
    unhealthy_threshold = 3
    matcher             = "200"
  }
}

resource "aws_lb_target_group" "web" {
  name        = substr("${var.prefix}-web", 0, 32)
  port        = 3000
  protocol    = "HTTP"
  target_type = "ip"
  vpc_id      = var.vpc_id

  health_check {
    enabled             = true
    path                = "/ar/sign-in"
    healthy_threshold   = 2
    unhealthy_threshold = 3
    matcher             = "200"
  }
}

resource "aws_lb_listener" "http" {
  load_balancer_arn = aws_lb.this.arn
  port              = 80
  protocol          = "HTTP"

  default_action {
    type = "redirect"

    redirect {
      port        = "443"
      protocol    = "HTTPS"
      status_code = "HTTP_301"
    }
  }
}

resource "aws_lb_listener" "https" {
  load_balancer_arn = aws_lb.this.arn
  port              = 443
  protocol          = "HTTPS"
  certificate_arn   = var.acm_certificate_arn
  ssl_policy        = "ELBSecurityPolicy-TLS13-1-2-2021-06"

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.web.arn
  }
}

resource "aws_lb_listener_rule" "api" {
  listener_arn = aws_lb_listener.https.arn
  priority     = 10

  action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.api.arn
  }

  condition {
    path_pattern {
      values = ["/v1/*", "/health"]
    }
  }
}

resource "aws_ecs_task_definition" "api" {
  family                   = "${var.prefix}-api"
  requires_compatibilities = [var.compute_platform]
  network_mode             = "awsvpc"
  cpu                      = tostring(var.api_task_cpu)
  memory                   = tostring(var.api_task_memory)
  execution_role_arn       = var.execution_role_arns.api
  task_role_arn            = var.api_task_role_arn

  container_definitions = jsonencode([{
    name      = "api"
    image     = var.api_image_uri
    essential = true
    portMappings = [{
      containerPort = 8000
      hostPort      = 8000
      protocol      = "tcp"
    }]
    environment = [
      { name = "TZ", value = "UTC" },
      { name = "DOLAB_ENV", value = var.run_mode },
      { name = "DOLAB_RESTORE_GENERATION", value = tostring(var.restore_generation) },
      { name = "DOLAB_STORAGE", value = "s3" },
      { name = "DOLAB_S3_BUCKET", value = var.photos_bucket },
      { name = "DOLAB_S3_REGION", value = var.aws_region },
      { name = "DOLAB_S3_ENCRYPTION", value = "AES256" },
      { name = "DOLAB_LEDGER_STORAGE", value = "s3" },
      { name = "DOLAB_LEDGER_BUCKET", value = var.ledger_bucket },
      { name = "DOLAB_SMTP_HOST", value = "email-smtp.${var.aws_region}.amazonaws.com" },
      { name = "DOLAB_SMTP_PORT", value = "587" },
      { name = "DOLAB_SMTP_TLS", value = "starttls" },
      { name = "DOLAB_MAIL_FROM", value = var.sender_address },
      { name = "DOLAB_WEB_URL", value = "https://${var.domain_name}" },
      { name = "DOLAB_CORS_ORIGINS", value = "https://${var.domain_name}" },
      { name = "DOLAB_TRUSTED_PROXIES", value = join(",", var.public_subnet_cidrs) },
    ]
    secrets = local.api_secrets
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        awslogs-group         = aws_cloudwatch_log_group.service["api"].name
        awslogs-region        = var.aws_region
        awslogs-stream-prefix = "api"
      }
    }
  }])
}

resource "aws_ecs_task_definition" "web" {
  family                   = "${var.prefix}-web"
  requires_compatibilities = [var.compute_platform]
  network_mode             = "awsvpc"
  cpu                      = tostring(var.web_task_cpu)
  memory                   = tostring(var.web_task_memory)
  execution_role_arn       = var.execution_role_arns.web
  task_role_arn            = var.web_task_role_arn

  container_definitions = jsonencode([{
    name      = "web"
    image     = var.web_image_uri
    essential = true
    portMappings = [{
      containerPort = 3000
      hostPort      = 3000
      protocol      = "tcp"
    }]
    environment = [
      { name = "TZ", value = "UTC" },
      { name = "DOLAB_API_URL", value = "https://${var.domain_name}/v1" },
      { name = "DOLAB_WEB_ORIGIN", value = "https://${var.domain_name}" },
    ]
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        awslogs-group         = aws_cloudwatch_log_group.service["web"].name
        awslogs-region        = var.aws_region
        awslogs-stream-prefix = "web"
      }
    }
  }])
}

resource "aws_ecs_task_definition" "scheduler" {
  family                   = "${var.prefix}-scheduler"
  requires_compatibilities = [var.compute_platform]
  network_mode             = "awsvpc"
  cpu                      = tostring(var.scheduler_task_cpu)
  memory                   = tostring(var.scheduler_task_memory)
  execution_role_arn       = var.execution_role_arns.scheduler
  task_role_arn            = var.scheduler_task_role_arn

  container_definitions = jsonencode([{
    name      = "scheduler"
    image     = var.scheduler_image_uri
    essential = true
    command = [
      "/bin/sh",
      "-c",
      "mkdir -p /generated && printf '%s' \"$DOLAB_LEDGER_PUBLIC_KEYS\" > /generated/ledger-public-keys && exec python /scheduler/scheduler.py",
    ]
    environment = [
      { name = "TZ", value = "UTC" },
      { name = "DOLAB_ENV", value = var.run_mode },
      { name = "DOLAB_STORAGE", value = "s3" },
      { name = "DOLAB_S3_BUCKET", value = var.photos_bucket },
      { name = "DOLAB_LEDGER_STORAGE", value = "s3" },
      { name = "DOLAB_LEDGER_BUCKET", value = var.ledger_bucket },
      { name = "SCHEDULER_STATE_DIR", value = "/tmp/dolab-scheduler-state" },
    ]
    secrets = local.scheduler_secrets
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        awslogs-group         = aws_cloudwatch_log_group.service["scheduler"].name
        awslogs-region        = var.aws_region
        awslogs-stream-prefix = "scheduler"
      }
    }
  }])
}

resource "aws_ecs_task_definition" "api_jobs" {
  family                   = "${var.prefix}-api-jobs"
  requires_compatibilities = [var.compute_platform]
  network_mode             = "awsvpc"
  cpu                      = tostring(var.api_jobs_task_cpu)
  memory                   = tostring(var.api_jobs_task_memory)
  execution_role_arn       = var.execution_role_arns.api_jobs
  task_role_arn            = var.api_task_role_arn

  container_definitions = jsonencode([{
    name      = "api-jobs"
    image     = var.api_jobs_image_uri
    essential = true
    command   = ["python", "/scheduler/scheduler.py", "--set", "api"]
    environment = [
      { name = "TZ", value = "UTC" },
      { name = "DOLAB_ENV", value = var.run_mode },
      { name = "DOLAB_STORAGE", value = "s3" },
      { name = "DOLAB_S3_BUCKET", value = var.photos_bucket },
      { name = "DOLAB_S3_REGION", value = var.aws_region },
      { name = "DOLAB_S3_ENCRYPTION", value = "AES256" },
      { name = "DOLAB_LEDGER_STORAGE", value = "s3" },
      { name = "DOLAB_LEDGER_BUCKET", value = var.ledger_bucket },
      { name = "DOLAB_SMTP_HOST", value = "email-smtp.${var.aws_region}.amazonaws.com" },
      { name = "DOLAB_SMTP_PORT", value = "587" },
      { name = "DOLAB_SMTP_TLS", value = "starttls" },
      { name = "DOLAB_MAIL_FROM", value = var.sender_address },
      { name = "DOLAB_WEB_URL", value = "https://${var.domain_name}" },
      { name = "DOLAB_CORS_ORIGINS", value = "https://${var.domain_name}" },
      { name = "DOLAB_TRUSTED_PROXIES", value = join(",", var.public_subnet_cidrs) },
      { name = "SCHEDULER_STATE_DIR", value = "/tmp/dolab-api-jobs-state" },
      { name = "DOLAB_RESTORE_GENERATION", value = tostring(var.restore_generation) },
    ]
    secrets = local.api_jobs_secrets
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        awslogs-group         = aws_cloudwatch_log_group.service["api-jobs"].name
        awslogs-region        = var.aws_region
        awslogs-stream-prefix = "api-jobs"
      }
    }
  }])
}

resource "aws_ecs_service" "api" {
  name            = "api"
  cluster         = aws_ecs_cluster.this.id
  task_definition = aws_ecs_task_definition.api.arn
  desired_count   = var.api_desired_count
  launch_type     = var.compute_platform

  network_configuration {
    subnets          = var.private_subnet_ids
    security_groups  = [var.task_security_group_id]
    assign_public_ip = false
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.api.arn
    container_name   = "api"
    container_port   = 8000
  }

  health_check_grace_period_seconds = 60
  depends_on                        = [aws_lb_listener_rule.api]
}

resource "aws_ecs_service" "web" {
  name            = "web"
  cluster         = aws_ecs_cluster.this.id
  task_definition = aws_ecs_task_definition.web.arn
  desired_count   = var.web_desired_count
  launch_type     = var.compute_platform

  network_configuration {
    subnets          = var.private_subnet_ids
    security_groups  = [var.task_security_group_id]
    assign_public_ip = false
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.web.arn
    container_name   = "web"
    container_port   = 3000
  }

  health_check_grace_period_seconds = 60
  depends_on                        = [aws_lb_listener.https]
}

resource "aws_ecs_service" "scheduler" {
  name            = "scheduler"
  cluster         = aws_ecs_cluster.this.id
  task_definition = aws_ecs_task_definition.scheduler.arn
  desired_count   = 1
  launch_type     = var.compute_platform

  network_configuration {
    subnets          = var.private_subnet_ids
    security_groups  = [var.task_security_group_id]
    assign_public_ip = false
  }
}

resource "aws_ecs_service" "api_jobs" {
  name            = "api-jobs"
  cluster         = aws_ecs_cluster.this.id
  task_definition = aws_ecs_task_definition.api_jobs.arn
  desired_count   = 1
  launch_type     = var.compute_platform

  network_configuration {
    subnets          = var.private_subnet_ids
    security_groups  = [var.task_security_group_id]
    assign_public_ip = false
  }
}
