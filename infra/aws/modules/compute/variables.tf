variable "prefix" {
  type = string
}

variable "run_mode" {
  type = string
}

variable "compute_platform" {
  type = string
}

variable "aws_region" {
  type = string
}

variable "vpc_id" {
  type = string
}

variable "domain_name" {
  type = string
}

variable "sender_address" {
  type = string
}

variable "acm_certificate_arn" {
  type = string
}

variable "restore_generation" {
  type = number
}

variable "photos_bucket" {
  type = string
}

variable "ledger_bucket" {
  type = string
}

variable "private_subnet_ids" {
  type = list(string)
}

variable "public_subnet_ids" {
  type = list(string)
}

variable "public_subnet_cidrs" {
  type = list(string)
}

variable "task_security_group_id" {
  type = string
}

variable "load_balancer_security_group_id" {
  type = string
}

variable "api_task_role_arn" {
  type = string
}

variable "web_task_role_arn" {
  type = string
}

variable "scheduler_task_role_arn" {
  type = string
}

variable "execution_role_arns" {
  type = map(string)
}

variable "api_secret_arns" {
  type = map(string)
}

variable "scheduler_secret_arns" {
  type = map(string)
}

variable "api_jobs_secret_arns" {
  type = map(string)
}

variable "api_image_uri" {
  type = string
}

variable "web_image_uri" {
  type = string
}

variable "scheduler_image_uri" {
  type = string
}

variable "api_jobs_image_uri" {
  type = string
}

variable "api_desired_count" {
  type = number
}

variable "web_desired_count" {
  type = number
}

variable "api_task_cpu" {
  type = number
}

variable "api_task_memory" {
  type = number
}

variable "web_task_cpu" {
  type = number
}

variable "web_task_memory" {
  type = number
}

variable "scheduler_task_cpu" {
  type = number
}

variable "scheduler_task_memory" {
  type = number
}

variable "api_jobs_task_cpu" {
  type = number
}

variable "api_jobs_task_memory" {
  type = number
}
