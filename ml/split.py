"""Odamlar bo'yicha bo'linish: kim o'qitishga ('train'), kim yakuniy testga ('test') tegishli.

Handbook: "test bo'lagini birinchi kuni ajrating va release'gacha ko'rmang". Shuning uchun:
  * Rol bir marta belgilanadi va bazada (user_split jadvali) saqlanadi: keyin hech qachon o'zgarmaydi.
  * Yangi odam qo'shilsa, faqat o'sha odamga rol beriladi, eskilarniki o'zgarmaydi.
  * Tanlash tasodifiy ko'rinadi, lekin aniq (odam ID'sining hashi bo'yicha), shuning uchun natijani
    qo'lda 'yaxshi chiqadigan' qilib tanlab bo'lmaydi.
"""
import hashlib

MIN_PEOPLE = 3          # kamida 2 ta o'qitishga va 1 ta testga
TEST_SHARE = 0.25


def bucket(user_id: str) -> int:
    """Odam ID'sidan 0..99 oralig'ida doimiy 'tasodifiy' son."""
    return int(hashlib.sha256(user_id.encode("utf-8")).hexdigest()[:8], 16) % 100


def assign_new_roles(user_ids, existing: dict[str, str], test_share: float = TEST_SHARE) -> dict[str, str]:
    """Hali roli yo'q odamlarga rol beradi. Faqat YANGI belgilashlarni qaytaradi; mavjudlarga tegmaydi.

    Odamlar soni MIN_PEOPLE dan kam bo'lsa hech narsa belgilanmaydi (bo'lib bo'lmaydi).
    """
    new_users = sorted(set(user_ids) - set(existing), key=lambda u: (bucket(u), u))
    total = len(existing) + len(new_users)
    if not new_users or total < MIN_PEOPLE:
        return {}

    if not existing:
        # Birinchi kun: 'hash'i eng kichik bo'lgan n_test ta odam testga, qolgani o'qitishga
        n_test = min(max(1, round(test_share * total)), total - 2)
        return {user: ("test" if i < n_test else "train") for i, user in enumerate(new_users)}

    # Keyinchalik qo'shilganlar: hash qoidasi bo'yicha
    return {user: ("test" if bucket(user) < test_share * 100 else "train") for user in new_users}
