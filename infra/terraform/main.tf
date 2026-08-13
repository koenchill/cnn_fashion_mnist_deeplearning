locals {
  name_prefix = "${var.project_name}-${var.environment}"
  enable_aws  = var.cloud == "aws" ? 1 : 0
  state_key   = "envs/${var.environment}/"

  tags = {
    Project     = var.project_name
    Environment = var.environment
    Cloud       = var.cloud == "" ? "unset" : var.cloud
    ManagedBy   = "terraform"
  }

  workload = {
    backend = {
      role             = "tflite-api"
      port             = 8000
      health_path      = "/health"
      ready_path       = "/ready"
      predict_path     = "/predict"
      image_repository = var.image_repository
      image_tag        = var.image_tag
      replica_count    = var.replica_count
      workers          = var.workers
      min_replicas     = var.min_replicas
      max_replicas     = var.max_replicas
      cpu_request      = var.cpu_request
      cpu_limit        = var.cpu_limit
      memory_request   = var.memory_request
      memory_limit     = var.memory_limit
      secret           = "API_TOKEN"
      model_object     = "models/model_dynamic_quant.tflite"
    }
    frontend = {
      role             = "fastapi-ui"
      port             = 8001
      health_path      = "/health"
      image_repository = var.frontend_image_repository
      image_tag        = var.frontend_image_tag
      replica_count    = var.frontend_replica_count
      cpu_request      = var.frontend_cpu_request
      cpu_limit        = var.frontend_cpu_limit
      memory_request   = var.frontend_memory_request
      memory_limit     = var.frontend_memory_limit
      api_browser_base = "/api"
      bff              = true
    }
    join = {
      public_path   = "/"
      api_prefix    = "/api"
      bff           = "frontend injects API_TOKEN; browser never holds the secret"
      ingress_class = "nginx"
      domain        = var.domain
    }
  }
}

data "aws_caller_identity" "current" {
  count = local.enable_aws
}

module "kms" {
  count  = local.enable_aws
  source = "./modules/kms"
  name   = local.name_prefix
  tags   = local.tags
}

module "network" {
  count              = local.enable_aws
  source             = "./modules/network"
  name               = local.name_prefix
  cidr_block         = var.vpc_cidr
  single_nat_gateway = var.single_nat_gateway
  tags               = local.tags
}

module "ecr_api" {
  count                = local.enable_aws
  source               = "./modules/ecr"
  repository_name      = "${var.project_name}/${var.environment}/api"
  kms_key_arn          = module.kms[0].key_arn
  image_tag_mutability = var.ecr_tag_mutability
  tags                 = local.tags
}

module "ecr_frontend" {
  count                = local.enable_aws
  source               = "./modules/ecr"
  repository_name      = "${var.project_name}/${var.environment}/frontend"
  kms_key_arn          = module.kms[0].key_arn
  image_tag_mutability = var.ecr_tag_mutability
  tags                 = local.tags
}

module "eks" {
  count                  = local.enable_aws
  source                 = "./modules/eks"
  name                   = var.cluster_name
  cluster_version        = var.cluster_version
  private_subnet_ids     = module.network[0].private_subnet_ids
  vpc_id                 = module.network[0].vpc_id
  kms_key_arn            = module.kms[0].key_arn
  endpoint_public_access = var.endpoint_public_access
  node_instance_types    = var.node_instance_types
  node_desired_size      = var.node_desired_size
  node_min_size          = var.node_min_size
  node_max_size          = var.node_max_size
  irsa_namespace         = var.kubernetes_namespace
  irsa_service_account   = var.irsa_service_account
  tags                   = local.tags
}

resource "aws_secretsmanager_secret" "api_token" {
  count                   = local.enable_aws
  name                    = "${local.name_prefix}/api/token"
  kms_key_id              = module.kms[0].key_arn
  recovery_window_in_days = 7
  tags                    = merge(local.tags, { Component = "backend" })
}

resource "aws_s3_bucket" "models" {
  count         = local.enable_aws
  bucket        = var.model_bucket_name
  force_destroy = false
  tags          = merge(local.tags, { Component = "backend" })
}

resource "aws_s3_bucket_public_access_block" "models" {
  count                   = local.enable_aws
  bucket                  = aws_s3_bucket.models[0].id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_versioning" "models" {
  count  = local.enable_aws
  bucket = aws_s3_bucket.models[0].id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "models" {
  count  = local.enable_aws
  bucket = aws_s3_bucket.models[0].id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = module.kms[0].key_arn
    }
    bucket_key_enabled = true
  }
}

resource "aws_s3_bucket_policy" "models_tls_only" {
  count  = local.enable_aws
  bucket = aws_s3_bucket.models[0].id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "DenyInsecureTransport"
      Effect    = "Deny"
      Principal = "*"
      Action    = "s3:*"
      Resource  = [aws_s3_bucket.models[0].arn, "${aws_s3_bucket.models[0].arn}/*"]
      Condition = {
        Bool = { "aws:SecureTransport" = "false" }
      }
    }]
  })
}

resource "aws_iam_role_policy" "api_irsa_model" {
  count = local.enable_aws
  name  = "${local.name_prefix}-api-model-s3"
  role  = module.eks[0].api_irsa_role_name
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid      = "ReadTfliteArtifact"
      Effect   = "Allow"
      Action   = ["s3:GetObject", "s3:ListBucket"]
      Resource = [aws_s3_bucket.models[0].arn, "${aws_s3_bucket.models[0].arn}/*"]
    }]
  })
}

data "aws_iam_policy_document" "kms_logs" {
  count = local.enable_aws
  statement {
    sid    = "EnableRootAccount"
    effect = "Allow"
    principals {
      type        = "AWS"
      identifiers = ["arn:aws:iam::${data.aws_caller_identity.current[0].account_id}:root"]
    }
    actions   = ["kms:*"]
    resources = ["*"]
  }
  statement {
    sid    = "AllowCloudWatchLogs"
    effect = "Allow"
    principals {
      type        = "Service"
      identifiers = ["logs.${var.region}.amazonaws.com"]
    }
    actions = [
      "kms:Encrypt",
      "kms:Decrypt",
      "kms:ReEncrypt*",
      "kms:GenerateDataKey*",
      "kms:DescribeKey",
    ]
    resources = ["*"]
  }
}

resource "aws_kms_key_policy" "platform" {
  count  = local.enable_aws
  key_id = module.kms[0].key_id
  policy = data.aws_iam_policy_document.kms_logs[0].json
}

resource "aws_cloudwatch_log_group" "backend" {
  count             = local.enable_aws
  name              = "/fashion-mnist/${var.environment}/backend"
  retention_in_days = 30
  kms_key_id        = module.kms[0].key_arn
  tags              = merge(local.tags, { Component = "backend" })
}

resource "aws_cloudwatch_log_group" "frontend" {
  count             = local.enable_aws
  name              = "/fashion-mnist/${var.environment}/frontend"
  retention_in_days = 30
  kms_key_id        = module.kms[0].key_arn
  tags              = merge(local.tags, { Component = "frontend" })
}

resource "aws_vpc_endpoint" "s3_models" {
  count             = local.enable_aws
  vpc_id            = module.network[0].vpc_id
  service_name      = "com.amazonaws.${var.region}.s3"
  vpc_endpoint_type = "Gateway"
  route_table_ids   = module.network[0].private_route_table_ids
  tags              = merge(local.tags, { Component = "backend" })
}

module "iam_github_oidc" {
  count               = local.enable_aws
  source              = "./modules/iam_github_oidc"
  name_prefix         = local.name_prefix
  github_org          = var.github_org
  github_repo         = var.github_repo
  ecr_repository_arns = [module.ecr_api[0].repository_arn, module.ecr_frontend[0].repository_arn]
  state_bucket_arn    = "arn:aws:s3:::${var.state_bucket_name}"
  state_key_prefix    = local.state_key
  lock_table_arn      = "arn:aws:dynamodb:${var.region}:${data.aws_caller_identity.current[0].account_id}:table/${var.lock_table_name}"
  manage_github_oidc  = var.manage_github_oidc
  tags                = local.tags
}
