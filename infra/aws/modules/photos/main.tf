resource "aws_s3_bucket" "this" {
  bucket        = var.bucket_name
  force_destroy = false
}

resource "aws_s3_bucket_public_access_block" "this" {
  bucket                  = aws_s3_bucket.this.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_versioning" "this" {
  bucket = aws_s3_bucket.this.id

  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "this" {
  bucket = aws_s3_bucket.this.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "this" {
  bucket = aws_s3_bucket.this.id

  dynamic "rule" {
    for_each = var.lifecycle.Rules
    iterator = lifecycle_rule

    content {
      id     = lifecycle_rule.value.ID
      status = lifecycle_rule.value.Status

      filter {
        prefix = try(lifecycle_rule.value.Filter.Prefix, "")
      }

      dynamic "noncurrent_version_expiration" {
        for_each = try(lifecycle_rule.value.NoncurrentVersionExpiration.NoncurrentDays, null) == null ? [] : [lifecycle_rule.value.NoncurrentVersionExpiration]

        content {
          noncurrent_days = noncurrent_version_expiration.value.NoncurrentDays
        }
      }

      dynamic "expiration" {
        for_each = try(lifecycle_rule.value.Expiration.ExpiredObjectDeleteMarker, null) == null ? [] : [lifecycle_rule.value.Expiration]

        content {
          expired_object_delete_marker = expiration.value.ExpiredObjectDeleteMarker
        }
      }

      dynamic "abort_incomplete_multipart_upload" {
        for_each = try(lifecycle_rule.value.AbortIncompleteMultipartUpload.DaysAfterInitiation, null) == null ? [] : [lifecycle_rule.value.AbortIncompleteMultipartUpload]

        content {
          days_after_initiation = abort_incomplete_multipart_upload.value.DaysAfterInitiation
        }
      }
    }
  }

  depends_on = [aws_s3_bucket_versioning.this]
}

resource "aws_s3_bucket_policy" "tls_only" {
  bucket = aws_s3_bucket.this.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "DenyInsecureTransport"
      Effect    = "Deny"
      Principal = "*"
      Action    = "s3:*"
      Resource  = [aws_s3_bucket.this.arn, "${aws_s3_bucket.this.arn}/*"]
      Condition = {
        Bool = {
          "aws:SecureTransport" = "false"
        }
      }
    }]
  })

  depends_on = [aws_s3_bucket_public_access_block.this]
}
