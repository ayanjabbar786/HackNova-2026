
from database import get_db_connection
from werkzeug.security import generate_password_hash, check_password_hash


def register_business(business_name, category, email, password):

    if not business_name or not email or not password:
        return False, "All required fields must be filled."

    if len(password) < 8:
        return False, "Password must contain at least 8 characters."

    email = email.strip().lower()

    conn = get_db_connection()

    try:
        cursor = conn.cursor()

        # Secure password hashing using PBKDF2
        password_hash = generate_password_hash(
            password,
            method="pbkdf2:sha256:600000"
        )

        cursor.execute("""
            INSERT INTO businesses
            (business_name, category, email, password_hash)
            VALUES (?, ?, ?, ?)
        """, (business_name.strip(), category, email, password_hash))

        business_id = cursor.lastrowid

        cursor.execute("""
            INSERT INTO business_settings
            (business_id, minimum_margin)
            VALUES (?, ?)
        """, (business_id, 20))

        conn.commit()

        return True, "Business registered successfully!"

    except Exception as error:
        conn.rollback()

        print("REGISTRATION DEBUG ERROR:", repr(error))

        if "UNIQUE constraint failed" in str(error):
            return False, "This email is already registered."

        return False, str(error)

    finally:
        conn.close()


def login_business(email, password):

    conn = get_db_connection()

    try:
        business = conn.execute("""
            SELECT id, business_name, email, password_hash
            FROM businesses
            WHERE email = ?
        """, (email.strip().lower(),)).fetchone()

        if business and check_password_hash(
            business["password_hash"], password
        ):
            return True, {
                "id": business["id"],
                "business_name": business["business_name"],
                "email": business["email"]
            }

        return False, "Invalid email or password."

    finally:
        conn.close()
