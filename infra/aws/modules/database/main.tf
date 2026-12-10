resource "aws_kms_key" "database" {
  description             = "DOLAB PostgreSQL storage encryption"
  enable_key_rotation     = true
  deletion_window_in_days = 30

  tags = {
    Name = "${var.prefix}-database-key"
  }
}

resource "aws_db_subnet_group" "this" {
  name       = "${var.prefix}-postgres"
  subnet_ids = var.private_subnet_ids
}

resource "aws_db_parameter_group" "this" {
  name   = "${var.prefix}-postgres16"
  family = "postgres16"

  parameter {
    name         = "timezone"
    value        = "UTC"
    apply_method = "immediate"
  }

  parameter {
    name         = "log_timezone"
    value        = "UTC"
    apply_method = "immediate"
  }
}

resource "aws_db_instance" "this" {
  identifier                  = "${var.prefix}-postgres"
  engine                      = "postgres"
  engine_version              = "16"
  instance_class              = var.instance_class
  allocated_storage           = var.allocated_storage_gb
  max_allocated_storage       = max(100, var.allocated_storage_gb)
  storage_type                = "gp3"
  storage_encrypted           = true
  kms_key_id                  = aws_kms_key.database.arn
  db_name                     = "dolab"
  username                    = "dolab_infra_admin"
  manage_master_user_password = true
  port                        = 5432
  publicly_accessible         = false
  multi_az                    = false
  backup_retention_period     = 14
  auto_minor_version_upgrade  = true
  deletion_protection         = true
  copy_tags_to_snapshot       = true
  db_subnet_group_name        = aws_db_subnet_group.this.name
  parameter_group_name        = aws_db_parameter_group.this.name
  vpc_security_group_ids      = [var.database_security_group_id]
  apply_immediately           = false

  backup_window      = "03:00-03:30"
  maintenance_window = "sun:04:00-sun:04:30"

  tags = {
    Name = "${var.prefix}-postgres"
  }
}

resource "aws_kms_key" "backup" {
  description             = "DOLAB database backup encryption"
  enable_key_rotation     = true
  deletion_window_in_days = 30
}

resource "aws_backup_vault" "this" {
  name        = "${var.prefix}-postgres"
  kms_key_arn = aws_kms_key.backup.arn
}

resource "aws_backup_plan" "this" {
  name = "${var.prefix}-postgres-daily"

  rule {
    rule_name         = "daily-postgres-snapshot"
    target_vault_name = aws_backup_vault.this.name
    schedule          = "cron(0 3 * * ? *)"

    lifecycle {
      delete_after = 25
    }
  }
}

data "aws_iam_policy_document" "backup_assume_role" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["backup.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "backup" {
  name               = "${var.prefix}-backup"
  assume_role_policy = data.aws_iam_policy_document.backup_assume_role.json
}

resource "aws_iam_role_policy_attachment" "backup" {
  role       = aws_iam_role.backup.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSBackupServiceRolePolicyForBackup"
}

resource "aws_backup_selection" "this" {
  name         = "${var.prefix}-postgres"
  iam_role_arn = aws_iam_role.backup.arn
  plan_id      = aws_backup_plan.this.id

  resources = [aws_db_instance.this.arn]
}
