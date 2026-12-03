from database.db_manager import (
    initialize_database,
    add_student,
    get_all_students
)


def register_student():

    print("\n--- Student Registration ---")

    name = input("Enter student name: ").strip()
    roll_no = input("Enter roll number: ").strip()
    department = input("Enter department: ").strip()

    if not name or not roll_no or not department:

        print("All fields are required")

        return

    add_student(name, roll_no, department)


def show_students():

    students = get_all_students()

    if not students:

        print("No students registered")

        return

    print("\n--- Registered Students ---")

    for student in students:

        print(f"Student ID: {student[0]}")
        print(f"Name: {student[1]}")
        print(f"Roll Number: {student[2]}")
        print(f"Department: {student[3]}")
        print("------------------------")


def main():

    initialize_database()

    while True:

        print("\n===== Multimodel AI Attendance System =====")
        print("1. Register Student")
        print("2. View All Students")
        print("3. Exit")

        choice = input("Enter your choice: ")

        if choice == "1":

            register_student()

        elif choice == "2":

            show_students()

        elif choice == "3":

            print("Program closed")
            break

        else:

            print("Invalid choice")


if __name__ == "__main__":

    main()