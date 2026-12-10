output "smtp_endpoint" {
  value = "email-smtp.${var.aws_region}.amazonaws.com"
}

output "dns_records" {
  value = {
    verification = {
      name  = "_amazonses.${var.domain_name}"
      type  = "TXT"
      value = aws_ses_domain_identity.this.verification_token
    }
    dkim = [
      for token in aws_ses_domain_dkim.this.dkim_tokens : {
        name  = "${token}._domainkey.${var.domain_name}"
        type  = "CNAME"
        value = "${token}.dkim.amazonses.com"
      }
    ]
    spf = {
      name  = var.domain_name
      type  = "TXT"
      value = "v=spf1 include:amazonses.com ~all"
    }
    dmarc = {
      name  = "_dmarc.${var.domain_name}"
      type  = "TXT"
      value = "v=DMARC1; p=none"
    }
  }
}
