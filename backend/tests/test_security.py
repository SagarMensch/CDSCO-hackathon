from app.core.security import hash_password, verify_password


def test_password_hashing():
    password = "SecurePass123!@#"
    hashed = hash_password(password)
    assert hashed != password
    assert verify_password(password, hashed)


def test_password_verification_failure():
    hashed = hash_password("correct_password")
    assert not verify_password("wrong_password", hashed)
