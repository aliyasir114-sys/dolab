variable "prefix" {
  type = string
}

variable "photos_bucket" {
  type = string
}

variable "ledger_bucket" {
  type = string
}

variable "ledger_kms_key_arn" {
  type = string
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
