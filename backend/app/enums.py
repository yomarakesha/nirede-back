from enum import StrEnum


class UserRole(StrEnum):
    user = "user"
    seller = "seller"
    admin = "admin"


class SocialProvider(StrEnum):
    google = "google"
    apple = "apple"


class Language(StrEnum):
    ru = "ru"
    tk = "tk"


class ModerationStatus(StrEnum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"


class PromotionKind(StrEnum):
    discount = "discount"  # "−30%"
    promo = "promo"  # "Акция": a gift, two for one
