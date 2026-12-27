variable "aws_region" {
  type        = string
  default     = "ap-south-1"
  description = "AWS region"
}

variable "project_name" {
  type    = string
  default = "devsecops-platform"
}

variable "cluster_name" {
  type    = string
  default = "devsecops-local-demo"
}

variable "environment" {
  type    = string
  default = "development"
}

variable "kubernetes_version" {
  type    = string
  default = "1.30"
}

variable "node_instance_type" {
  type    = string
  default = "t3.small"
}

variable "node_desired_size" {
  type    = number
  default = 2
}
