output "load_balancer_dns_name" {
  description = "Public ALB hostname; point the chosen site domain to it after reviewing DNS."
  value       = module.compute.load_balancer_dns_name
}

output "photos_bucket_name" {
  value = module.photos.bucket_name
}

output "ledger_bucket_name" {
  value = module.ledger.bucket_name
}

output "database_endpoint" {
  description = "Private RDS endpoint; never contains credentials."
  value       = module.database.endpoint
}

output "rds_master_secret_arn" {
  description = "AWS-managed RDS master secret; use only for the separately approved bootstrap step."
  value       = module.database.master_secret_arn
}

output "ses_dns_records" {
  description = "SES verification, SPF, DKIM, and DMARC records. Publish only after checking existing DNS."
  value       = module.ses.dns_records
}

output "ses_smtp_endpoint" {
  description = "Regional SES SMTP host; SMTP credentials are entered into Secrets Manager separately."
  value       = module.ses.smtp_endpoint
}
