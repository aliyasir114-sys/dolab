data "aws_caller_identity" "current" {}

locals {
  resource_prefix = "dolab-${var.run_mode}-${data.aws_caller_identity.current.account_id}-${var.aws_region}"
}

module "network" {
  source = "./modules/network"

  name                   = local.resource_prefix
  vpc_cidr               = var.vpc_cidr
  availability_zone_count = var.availability_zone_count
}

module "photos" {
  source = "./modules/photos"

  bucket_name = "${local.resource_prefix}-photos"
  lifecycle   = jsondecode(file("${path.root}/../../ops/storage/photos-lifecycle.json"))
}

module "ledger" {
  source = "./modules/ledger"

  bucket_name = "${local.resource_prefix}-ledger"
}

module "secrets" {
  source = "./modules/secrets"

  prefix = local.resource_prefix
}

module "iam" {
  source = "./modules/iam"

  prefix           = local.resource_prefix
  photos_bucket    = module.photos.bucket_name
  ledger_bucket    = module.ledger.bucket_name
  ledger_kms_key_arn = module.ledger.kms_key_arn
  api_secret_arns  = module.secrets.api_secret_arns
  scheduler_secret_arns = module.secrets.scheduler_secret_arns
  api_jobs_secret_arns  = module.secrets.api_jobs_secret_arns
}

module "database" {
  source = "./modules/database"

  prefix              = local.resource_prefix
  private_subnet_ids  = module.network.private_subnet_ids
  database_security_group_id = module.network.database_security_group_id
  instance_class      = var.db_instance_class
  allocated_storage_gb = var.db_allocated_storage_gb
}

module "ses" {
  source = "./modules/ses"

  aws_region      = var.aws_region
  domain_name     = var.domain_name
  sender_address  = var.sender_address
  route53_zone_id = var.route53_zone_id
}

module "compute" {
  source = "./modules/compute"

  prefix                  = local.resource_prefix
  run_mode                = var.run_mode
  compute_platform        = var.compute_platform
  aws_region              = var.aws_region
  vpc_id                  = module.network.vpc_id
  domain_name             = var.domain_name
  sender_address          = var.sender_address
  acm_certificate_arn     = var.acm_certificate_arn
  restore_generation      = var.restore_generation
  photos_bucket           = module.photos.bucket_name
  ledger_bucket           = module.ledger.bucket_name
  private_subnet_ids      = module.network.private_subnet_ids
  public_subnet_ids       = module.network.public_subnet_ids
  public_subnet_cidrs     = module.network.public_subnet_cidrs
  task_security_group_id  = module.network.task_security_group_id
  load_balancer_security_group_id = module.network.load_balancer_security_group_id
  api_task_role_arn       = module.iam.api_task_role_arn
  web_task_role_arn       = module.iam.web_task_role_arn
  scheduler_task_role_arn = module.iam.scheduler_task_role_arn
  execution_role_arns     = module.iam.execution_role_arns
  api_secret_arns         = module.secrets.api_secret_arns
  scheduler_secret_arns   = module.secrets.scheduler_secret_arns
  api_jobs_secret_arns    = module.secrets.api_jobs_secret_arns
  api_image_uri           = var.api_image_uri
  web_image_uri           = var.web_image_uri
  scheduler_image_uri     = var.scheduler_image_uri
  api_jobs_image_uri      = var.api_jobs_image_uri
  api_desired_count       = var.api_desired_count
  web_desired_count       = var.web_desired_count
  api_task_cpu            = var.api_task_cpu
  api_task_memory         = var.api_task_memory
  web_task_cpu            = var.web_task_cpu
  web_task_memory         = var.web_task_memory
  scheduler_task_cpu      = var.scheduler_task_cpu
  scheduler_task_memory   = var.scheduler_task_memory
  api_jobs_task_cpu       = var.api_jobs_task_cpu
  api_jobs_task_memory    = var.api_jobs_task_memory
}

module "budget" {
  source = "./modules/budget"

  name                = "${local.resource_prefix}-monthly"
  monthly_limit_usd   = var.monthly_cost_limit_usd
  alert_email         = var.budget_alert_email
}
