output "api_task_role_arn" {
  value = aws_iam_role.api_task.arn
}

output "web_task_role_arn" {
  value = aws_iam_role.web_task.arn
}

output "scheduler_task_role_arn" {
  value = aws_iam_role.scheduler_task.arn
}

output "execution_role_arns" {
  value = { for name, role in aws_iam_role.execution : name => role.arn }
}

output "file_cleaner_user_name" {
  value = aws_iam_user.file_cleaner.name
}

output "ledger_reader_user_name" {
  value = aws_iam_user.ledger_reader.name
}
