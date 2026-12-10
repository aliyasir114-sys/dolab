locals {
  api_secrets = toset([
    "DOLAB_DATABASE_URL",
    "DOLAB_JWT_SECRET",
    "DOLAB_LEDGER_SIGNING_KEY",
    "DOLAB_LEDGER_KEY_ID",
    "DOLAB_SMTP_USER",
    "DOLAB_SMTP_PASSWORD",
  ])
  scheduler_secrets = toset([
    "FILE_CLEANER_DATABASE_URL",
    "RECONCILER_DATABASE_URL",
    "FILE_CLEANER_ACCESS_KEY_ID",
    "FILE_CLEANER_SECRET_ACCESS_KEY",
    "LEDGER_READER_ACCESS_KEY_ID",
    "LEDGER_READER_SECRET_ACCESS_KEY",
    "DOLAB_LEDGER_PUBLIC_KEYS",
  ])
}

resource "aws_secretsmanager_secret" "api" {
  for_each = local.api_secrets

  name                    = "${var.prefix}/${lower(each.value)}"
  description             = "DOLAB runtime value; populate through the approved secrets process."
  recovery_window_in_days = 7
}

resource "aws_secretsmanager_secret" "scheduler" {
  for_each = local.scheduler_secrets

  name                    = "${var.prefix}/${lower(each.value)}"
  description             = "DOLAB scheduler runtime value; populate through the approved secrets process."
  recovery_window_in_days = 7
}

output "api_secret_arns" {
  value = { for name, secret in aws_secretsmanager_secret.api : name => secret.arn }
}

output "scheduler_secret_arns" {
  value = { for name, secret in aws_secretsmanager_secret.scheduler : name => secret.arn }
}

output "api_jobs_secret_arns" {
  value = { DOLAB_DATABASE_URL = aws_secretsmanager_secret.api["DOLAB_DATABASE_URL"].arn }
}
