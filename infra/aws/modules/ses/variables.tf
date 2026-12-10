variable "aws_region" {
  type = string
}

variable "domain_name" {
  type = string
}

variable "sender_address" {
  type = string
}

variable "route53_zone_id" {
  type    = string
  default = ""
}
