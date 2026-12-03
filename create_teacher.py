
from getpass import getpass

from database.db_manager import initialize_database

from auth.user_manager import (
    initialize_users_table,
    create_user
)


def main():

    initialize_database()

    initialize_users_table()

    print("\n================================")
    print("CREATE TEACHER ACCOUNT")
    print("================================\n")

    full_name = input(
        "Enter teacher full name: "
    ).strip()

    username = input(
        "Enter username: "
    ).strip()

    password = getpass(
        "Enter password (minimum 10 characters): "
    )

    confirm_password = getpass(
        "Confirm password: "
    )

    if password != confirm_password:

        print("Passwords do not match")

        return

    try:

        user_id = create_user(

            username=username,

            password=password,

            full_name=full_name,

            role="teacher"
        )

        print("\nTeacher created successfully")

        print("User ID:", user_id)

        print("Username:", username.lower())

        print("Role: Teacher")

    except ValueError as error:

        print("Error:", error)


if __name__ == "__main__":

    main()