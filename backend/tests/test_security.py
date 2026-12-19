from app.security import generate_otp


def test_otp_has_five_digits():
    codes = [generate_otp() for _ in range(200)]
    assert all(len(c) == 5 and c.isdigit() for c in codes)
    assert len(set(codes)) > 100
