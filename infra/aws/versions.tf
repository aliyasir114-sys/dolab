terraform {
  required_version = "= 1.17.3"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "= 6.75.0"
    }
  }

  # Backend selection is deliberately deferred until Ali chooses the state bucket.
  # backend "s3" {
  #   bucket         = "<chosen-state-bucket>"
  #   key            = "dolab/<environment>/terraform.tfstate"
  #   region         = "<chosen-state-region>"
  #   encrypt        = true
  #   use_lockfile   = true
  # }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Application = "DOLAB"
      Environment = var.run_mode
      ManagedBy   = "Terraform"
    }
  }
}
