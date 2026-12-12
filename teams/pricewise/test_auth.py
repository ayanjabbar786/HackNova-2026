
from auth import register_business, login_business

print("=== PRICE PULSE AI AUTH TEST ===")

business_name = input("Business name: ")
category = input("Business category: ")
email = input("Email: ")

# Password will be visible while typing (testing only)
password = input("Create password (minimum 8 characters): ")

success, message = register_business(
    business_name,
    category,
    email,
    password
)

print("\nRegistration:", message)

if success:
    login_password = input("\nEnter password to login: ")

    login_success, result = login_business(email, login_password)

    if login_success:
        print("\nLogin successful!")
        print("Business ID:", result["id"])
        print("Business Name:", result["business_name"])
        print("Email:", result["email"])
    else:
        print("\nLogin failed:", result)
