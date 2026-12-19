class AppError(Exception):
    """Kullanıcıya olduğu gibi gösterilebilecek, Türkçe mesajlı hata."""


class ConfigurationError(AppError):
    """Eksik veya hatalı ayar."""


class IntegrationError(AppError):
    """Satta, Logo SQL veya LogoBridge tarafında oluşan hata."""
