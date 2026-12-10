data "aws_iam_policy_document" "ecs_tasks_assume_role" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["ecs-tasks.amazonaws.com"]
    }
  }
}

locals {
  execution_secret_arns = {
    api       = var.api_secret_arns
    web       = {}
    scheduler = var.scheduler_secret_arns
    api_jobs  = var.api_jobs_secret_arns
  }
}

resource "aws_iam_role" "api_task" {
  name               = "${var.prefix}-api-task"
  assume_role_policy = data.aws_iam_policy_document.ecs_tasks_assume_role.json
}

resource "aws_iam_role" "web_task" {
  name               = "${var.prefix}-web-task"
  assume_role_policy = data.aws_iam_policy_document.ecs_tasks_assume_role.json
}

resource "aws_iam_role_policy" "api_storage" {
  name = "DOLABPhotoAndLedgerAccess"
  role = aws_iam_role.api_task.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid      = "PhotoObjects"
        Effect   = "Allow"
        Action   = ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"]
        Resource = "arn:aws:s3:::${var.photos_bucket}/*"
      },
      {
        Sid      = "ListPhotos"
        Effect   = "Allow"
        Action   = ["s3:ListBucket"]
        Resource = "arn:aws:s3:::${var.photos_bucket}"
      },
      {
        Sid      = "AppendLedgerEntries"
        Effect   = "Allow"
        Action   = ["s3:PutObject"]
        Resource = "arn:aws:s3:::${var.ledger_bucket}/*"
      },
      {
        Sid      = "EncryptLedgerEntries"
        Effect   = "Allow"
        Action   = ["kms:Encrypt", "kms:GenerateDataKey"]
        Resource = var.ledger_kms_key_arn
      },
    ]
  })
}

resource "aws_iam_role" "scheduler_task" {
  name               = "${var.prefix}-scheduler-task"
  assume_role_policy = data.aws_iam_policy_document.ecs_tasks_assume_role.json
}

resource "aws_iam_role" "execution" {
  for_each = local.execution_secret_arns

  name               = "${var.prefix}-${each.key}-execution"
  assume_role_policy = data.aws_iam_policy_document.ecs_tasks_assume_role.json
}

resource "aws_iam_role_policy_attachment" "execution" {
  for_each = aws_iam_role.execution

  role       = each.value.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

resource "aws_iam_role_policy" "read_runtime_secrets" {
  for_each = {
    for name, arns in local.execution_secret_arns : name => arns
    if length(arns) > 0
  }

  name = "ReadOnlyAssignedRuntimeSecrets"
  role = aws_iam_role.execution[each.key].id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["secretsmanager:GetSecretValue"]
      Resource = values(each.value)
    }]
  })
}

resource "aws_iam_user" "file_cleaner" {
  name = "${var.prefix}-file-cleaner"
}

resource "aws_iam_user_policy" "file_cleaner" {
  name = "DeletePhotoObjectsOnly"
  user = aws_iam_user.file_cleaner.name

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid      = "DeletePhotoFilesOnly"
      Effect   = "Allow"
      Action   = ["s3:DeleteObject"]
      Resource = "arn:aws:s3:::${var.photos_bucket}/*"
    }]
  })
}

resource "aws_iam_user" "ledger_reader" {
  name = "${var.prefix}-ledger-reader"
}

resource "aws_iam_user_policy" "ledger_reader" {
  name = "ReadLedgerOnly"
  user = aws_iam_user.ledger_reader.name

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid      = "ListLedger"
        Effect   = "Allow"
        Action   = ["s3:ListBucket"]
        Resource = "arn:aws:s3:::${var.ledger_bucket}"
      },
      {
        Sid      = "ReadLedgerEntries"
        Effect   = "Allow"
        Action   = ["s3:GetObject"]
        Resource = "arn:aws:s3:::${var.ledger_bucket}/*"
      },
      {
        Sid      = "DecryptLedgerEntries"
        Effect   = "Allow"
        Action   = ["kms:Decrypt"]
        Resource = var.ledger_kms_key_arn
      },
    ]
  })
}
