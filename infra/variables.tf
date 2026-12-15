variable "project_id" {
  type = string
}

variable "region" {
  type = string
}

variable "environment" {
  type = string
  validation {
    condition     = contains(["dev", "prod"], var.environment)
    error_message = "El ambiente debe ser dev o prod."
  }
}

variable "sql_tier" {
  type = string
}

variable "sql_disk_gb" {
  type = number
}

variable "sql_availability" {
  type = string
}

variable "enable_composer" {
  type    = bool
  default = true
}

variable "composer_image" {
  type    = string
  default = null
}

variable "allow_data_destroy" {
  type    = bool
  default = false
}

variable "engineer_members" {
  description = "Principales IAM de ingeniería. Ejemplo: group:engineering@example.com."
  type        = set(string)
  default     = []
}

variable "analyst_members" {
  description = "Principales IAM de analítica."
  type        = set(string)
  default     = []
}

variable "admin_members" {
  description = "Principales IAM que administran la plataforma LogiTrack."
  type        = set(string)
  default     = []
}

variable "iam_test_operator" {
  description = "Principal facultado para personificar las cuentas de prueba de dev."
  type        = string
  default     = null

  validation {
    condition     = var.iam_test_operator == null || var.environment == "dev"
    error_message = "La personificación de prueba solo se permite en dev."
  }
}

variable "sql_password_revision" {
  description = "Incrementar para rotar la contraseña del usuario de carga."
  type        = number
  default     = 1
}
