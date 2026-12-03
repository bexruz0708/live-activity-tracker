from backend import security


def test_password_roundtrip():
    salt, pw_hash = security.hash_password("secret123")
    assert security.verify_password("secret123", salt, pw_hash)
    assert not security.verify_password("wrong-password", salt, pw_hash)


def test_same_password_gives_different_hashes():
    # tasodifiy 'tuz' tufayli ikki odamning bir xil paroli bazada bir xil ko'rinmaydi
    salt1, hash1 = security.hash_password("secret123")
    salt2, hash2 = security.hash_password("secret123")
    assert salt1 != salt2
    assert hash1 != hash2


def test_tokens_are_unique_and_stored_hashed():
    t1, t2 = security.new_token(), security.new_token()
    assert t1 != t2
    assert security.hash_token(t1) != t1
    assert security.hash_token(t1) == security.hash_token(t1)


def test_user_id_format():
    uid = security.new_user_id()
    assert uid.startswith("u_")
    assert len(uid) == 12
