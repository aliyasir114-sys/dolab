variable "aws_region" {
  description = "AWS Region, still undecided under issue #97."
  type        = string

  validation {
    condition     = can(regex("^[a-z]{2}(-gov)?-[a-z]+-[0-9]+$", var.aws_region))
    error_message = "aws_region must be an AWS region identifier."
  }
}

variable "domain_name" {
  description = "Domain used for the DOLAB site and SES identity; no domain has been selected."
  type        = string

  validation {
    condition     = can(regex("^[A-Za-z0-9.-]+\\.[A-Za-z]{2,}$", var.domain_name))
    error_message = "domain_name must be a DNS name without a scheme or path."
  }
}

variable "sender_address" {
  description = "Verified SES sender address; no sender has been selected."
  type        = string

  validation {
    condition     = can(regex("^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$", var.sender_address))
    error_message = "sender_address must be an email address."
  }
}

variable "run_mode" {
  description = "DOLAB runtime mode, still undecided under issue #97."
  type        = string

  validation {
    condition     = contains(["staging", "production"], var.run_mode)
    error_message = "run_mode must be staging or production."
  }
}

variable "compute_platform" {
  description = "Compute platform selected for this draft. Only ECS Fargate is implemented; confirm before applying."
  type        = string

  validation {
    condition     = var.compute_platform == "FARGATE"
    error_message = "This draft currently implements ECS Fargate only; replace the compute module before choosing another platform."
  }
}

variable "monthly_cost_limit_usd" {
  description = "Monthly AWS Budgets limit in USD; the limit has not been chosen."
  type        = number

  validation {
    condition     = var.monthly_cost_limit_usd > 0
    error_message = "monthly_cost_limit_usd must be greater than zero."
  }
}

variable "budget_alert_email" {
  description = "Optional recipient for 80% and 100% actual-spend notifications."
  type        = string
  default     = ""
}

variable "route53_zone_id" {
  description = "Route 53 hosted-zone ID for the SES domain, if the domain is hosted in Route 53."
  type        = string
  default     = ""
}

variable "acm_certificate_arn" {
  description = "ACM certificate ARN for the HTTPS load balancer; provision/validate it separately."
  type        = string
}

variable "restore_generation" {
  description = "Value approved by the deploy gate from ops/restore-generations.json on main."
  type        = number

  validation {
    condition     = var.restore_generation >= 0 && floor(var.restore_generation) == var.restore_generation
    error_message = "restore_generation must be a non-negative integer."
  }
}

variable "api_image_uri" {
  description = "Immutable API image URI; image publishing is outside this draft."
  type        = string
}

variable "web_image_uri" {
  description = "Immutable web image URI built with the selected public API URL."
  type        = string
}

variable "scheduler_image_uri" {
  description = "Image containing /scheduler/scheduler.py; the current API Dockerfile does not include it."
  type        = string
}

variable "api_jobs_image_uri" {
  description = "Image containing /scheduler/scheduler.py and the API runtime."
  type        = string
}

variable "vpc_cidr" {
  description = "Private address range for the new VPC."
  type        = string
  default     = "10.40.0.0/16"
}

variable "availability_zone_count" {
  description = "Number of Availability Zones for the VPC."
  type        = number
  default     = 2

  validation {
    condition     = var.availability_zone_count >= 2 && var.availability_zone_count <= 3
    error_message = "availability_zone_count must be 2 or 3."
  }
}

variable "db_instance_class" {
  description = "Initial PostgreSQL instance size; confirm with the selected monthly budget."
  type        = string
  default     = "db.t4g.micro"
}

variable "db_allocated_storage_gb" {
  description = "Initial encrypted database storage in GiB."
  type        = number
  default     = 20
}

variable "api_desired_count" {
  type        = number
  default     = 2
  description = "API task count; the initial Fargate assumption is two stateless tasks."
}

variable "web_desired_count" {
  type        = number
  default     = 1
  description = "Initial web task count."
}

variable "api_task_cpu" {
  type        = number
  default     = 256
  description = "API task CPU units."
}

variable "api_task_memory" {
  type        = number
  default     = 512
  description = "API task memory in MiB."
}

variable "web_task_cpu" {
  type        = number
  default     = 256
  description = "Web task CPU units."
}

variable "web_task_memory" {
  type        = number
  default     = 512
  description = "Web task memory in MiB."
}

variable "scheduler_task_cpu" {
  type        = number
  default     = 256
  description = "Scheduler task CPU units."
}

variable "scheduler_task_memory" {
  type        = number
  default     = 512
  description = "Scheduler task memory in MiB."
}

variable "api_jobs_task_cpu" {
  type        = number
  default     = 256
  description = "api-jobs task CPU units."
}

variable "api_jobs_task_memory" {
  type        = number
  default     = 512
  description = "api-jobs task memory in MiB."
}
