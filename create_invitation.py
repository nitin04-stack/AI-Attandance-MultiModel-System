from database.db_manager import initialize_database

from auth.user_manager import initialize_users_table

from auth.invitation_manager import (
    initialize_invitations_table,
    create_invitation
)


def main():

    initialize_database()

    initialize_users_table()

    initialize_invitations_table()

    print("\n==============================")
    print("CREATE STUDENT INVITATION")
    print("==============================")

    roll_no = input(
        "Enter registered student roll number: "
    ).strip()

    try:

        code = create_invitation(
            "student",
            roll_no
        )

        print("\nInvitation created successfully")

        print("Roll Number:", roll_no)

        print("Invitation Code:", code)

        print("Validity: 24 hours")

        print("Usage: One time only")

        print("Share privately with the student.")

    except ValueError as error:

        print("Error:", error)


if __name__ == "__main__":

    main()