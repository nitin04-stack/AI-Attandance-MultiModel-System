import ResponsiveSelect from "./ResponsiveSelect";

import { useEffect, useRef, useState } from "react";

import {
    Users,
    UserPlus,
    ScanFace,
    Search,
    CheckCircle,
    Clock,
    KeyRound,
    BarChart3,
    RefreshCw,
    AlertCircle,
    LoaderCircle
} from "lucide-react";

import {
    getStudents,
    registerStudent
} from "../services/api";

import FaceEnrollment from "./FaceEnrollment";

import StudentInvitation from "./StudentInvitation";

import StudentAnalytics from "./StudentAnalytics";


// ==========================================
// INITIAL REGISTRATION FORM
// ==========================================

const initialForm = {

    name: "",

    roll_no: "",

    department: ""
};


// ==========================================
// STUDENT MANAGEMENT COMPONENT
// ==========================================

export default function StudentManagement() {

    const [students, setStudents] = useState([]);

    const [search, setSearch] = useState("");

    const [loading, setLoading] = useState(true);

    const [saving, setSaving] = useState(false);

    const [message, setMessage] = useState("");

    const [error, setError] = useState("");


    // Registration form

    const [form, setForm] = useState({
        ...initialForm
    });


    // Face enrollment

    const [selectedStudent, setSelectedStudent] =
        useState(null);

    const enrollmentRef = useRef(null);


    // Student invitation

    const [invitationStudent, setInvitationStudent] =
        useState(null);


    // Individual student analytics

    const [analyticsStudent, setAnalyticsStudent] =
        useState(null);

    const analyticsRef = useRef(null);


    // ==========================================
    // LOAD STUDENTS
    // ==========================================

    useEffect(() => {

        const controller = new AbortController();

        let disposed = false;

        async function loadStudents() {

            setLoading(true);

            setError("");

            try {

                const data = await getStudents(
                    controller.signal
                );

                if (!disposed) {

                    setStudents(
                        data.students || []
                    );
                }

            } catch (err) {

                if (
                    !disposed &&
                    err.name !== "AbortError"
                ) {

                    setError(err.message);
                }

            } finally {

                if (!disposed) {

                    setLoading(false);
                }
            }
        }

        loadStudents();

        return () => {

            disposed = true;

            controller.abort();
        };

    }, []);


    // ==========================================
    // SCROLL TO FACE ENROLLMENT
    // ==========================================

    useEffect(() => {

        if (
            selectedStudent &&
            enrollmentRef.current
        ) {

            enrollmentRef.current.scrollIntoView({

                behavior: "smooth",

                block: "start"
            });
        }

    }, [selectedStudent]);


    // ==========================================
    // SCROLL TO STUDENT ANALYTICS
    // ==========================================

    useEffect(() => {

        if (
            analyticsStudent &&
            analyticsRef.current
        ) {

            analyticsRef.current.scrollIntoView({

                behavior: "smooth",

                block: "start"
            });
        }

    }, [analyticsStudent]);


    // ==========================================
    // REFRESH STUDENTS
    // ==========================================

    async function refreshStudents() {

        setLoading(true);

        setError("");

        try {

            const data = await getStudents();

            setStudents(
                data.students || []
            );

        } catch (err) {

            setError(err.message);

        } finally {

            setLoading(false);
        }
    }


    // ==========================================
    // HANDLE REGISTRATION INPUT
    // ==========================================

    function handleChange(event) {

        const { name, value } = event.target;

        setForm(previous => ({

            ...previous,

            [name]: value
        }));
    }


    // ==========================================
    // REGISTER STUDENT
    // ==========================================

    async function handleSubmit(event) {

        event.preventDefault();

        if (saving) return;

        setMessage("");

        setError("");


        const name = form.name.trim();

        const rollNo = form.roll_no
            .trim()
            .toUpperCase();

        const department = form.department.trim();


        if (
            !name ||
            !rollNo ||
            !department
        ) {

            setError(
                "Please fill all required fields."
            );

            return;
        }


        setSaving(true);

        try {

            await registerStudent({

                name: name,

                roll_no: rollNo,

                department: department
            });


            setMessage(
                `${name} registered successfully.`
            );


            setForm({
                ...initialForm
            });


            await refreshStudents();

        } catch (err) {

            setError(err.message);

        } finally {

            setSaving(false);
        }
    }


    // ==========================================
    // OPEN FACE ENROLLMENT
    // ==========================================

    function handleCaptureFace(student) {

        setError("");

        setMessage("");

        setAnalyticsStudent(null);

        setSelectedStudent(student);
    }


    // ==========================================
    // CLOSE FACE ENROLLMENT
    // ==========================================

    function handleCloseEnrollment() {

        setSelectedStudent(null);
    }


    // ==========================================
    // FACE ENROLLMENT SUCCESS
    // ==========================================

    async function handleEnrollmentSuccess() {

        setMessage(
            "Student face enrollment completed successfully."
        );

        setSelectedStudent(null);

        await refreshStudents();
    }


    // ==========================================
    // OPEN STUDENT INVITATION
    // ==========================================

    function handleInvitation(student) {

        setError("");

        setInvitationStudent(student);
    }


    // ==========================================
    // OPEN STUDENT ANALYTICS
    // ==========================================

    function handleAnalytics(student) {

        setError("");

        setMessage("");

        setAnalyticsStudent(student);
    }


    // ==========================================
    // STUDENT STATISTICS
    // ==========================================

    const totalStudents = students.length;


    const enrolledStudents = students.filter(

        student =>

            Number(student.face_samples || 0) >= 5

    ).length;


    const pendingStudents =

        totalStudents - enrolledStudents;


    // ==========================================
    // FILTER STUDENTS
    // ==========================================

    const filteredStudents = students.filter(

        student => {

            const searchText = search
                .trim()
                .toLowerCase();

            const studentData =

                `${student.student_id} ${student.name || ""} ${student.roll_no || ""} ${student.department || ""}`;


            return studentData

                .toLowerCase()

                .includes(searchText);
        }
    );


    // ==========================================
    // STUDENT MANAGEMENT UI
    // ==========================================

    return (

        <div className="student-management">


            {/* =================================
                STUDENT INVITATION MODAL
            ================================= */}

            {invitationStudent && (

                <StudentInvitation

                    key={invitationStudent.student_id}

                    student={invitationStudent}

                    onClose={() =>
                        setInvitationStudent(null)
                    }

                />

            )}


            {/* =================================
                STUDENT ANALYTICS PANEL
            ================================= */}

            {analyticsStudent && (

                <div

                    ref={analyticsRef}

                    className="sa-teacher-panel"

                    style={{
                        scrollMarginTop: "20px"
                    }}

                >

                    <StudentAnalytics

                        key={analyticsStudent.student_id}

                        studentId={
                            analyticsStudent.student_id
                        }

                        onClose={() =>
                            setAnalyticsStudent(null)
                        }

                    />

                </div>

            )}


            {/* =================================
                FACE ENROLLMENT PANEL
            ================================= */}

            {selectedStudent && (

                <div

                    ref={enrollmentRef}

                    style={{
                        scrollMarginTop: "20px"
                    }}

                >

                    <FaceEnrollment

                        key={selectedStudent.student_id}

                        student={selectedStudent}

                        onClose={
                            handleCloseEnrollment
                        }

                        onSuccess={
                            handleEnrollmentSuccess
                        }

                    />

                </div>

            )}


            {/* =================================
                STUDENT STATISTICS
            ================================= */}

            <div className="student-stats">


                <div className="student-stat-card">

                    <div className="student-stat-icon">

                        <Users size={28} />

                    </div>

                    <div>

                        <p>Total Students</p>

                        <h2>{totalStudents}</h2>

                    </div>

                </div>


                <div className="student-stat-card">

                    <div
                        className="student-stat-icon"
                        style={{
                            color: "#16a34a",
                            background: "#dcfce7"
                        }}
                    >

                        <CheckCircle size={28} />

                    </div>

                    <div>

                        <p>Enrolled Students</p>

                        <h2>{enrolledStudents}</h2>

                    </div>

                </div>


                <div className="student-stat-card">

                    <div
                        className="student-stat-icon"
                        style={{
                            color: "#d97706",
                            background: "#fef3c7"
                        }}
                    >

                        <Clock size={28} />

                    </div>

                    <div>

                        <p>Pending Enrollment</p>

                        <h2>{pendingStudents}</h2>

                    </div>

                </div>

            </div>


            {/* =================================
                STUDENT REGISTRATION FORM
            ================================= */}

            <div className="student-panel">

                <div className="student-panel-header">

                    <div>

                        <h2>

                            <UserPlus size={23} />

                            Register New Student

                        </h2>

                        <p>

                            Add a new student to the
                            classroom database.

                        </p>

                    </div>

                </div>


                <form

                    className="student-form"

                    onSubmit={handleSubmit}

                >

                    {/* FULL NAME */}

                    <div className="student-form-group">

                        <label htmlFor="student_name">

                            Full Name

                        </label>

                        <input

                            id="student_name"

                            type="text"

                            name="name"

                            placeholder="Enter student full name"

                            value={form.name}

                            onChange={handleChange}

                            disabled={saving}

                            required

                        />

                    </div>


                    {/* ROLL NUMBER */}

                    <div className="student-form-group">

                        <label htmlFor="student_roll">

                            Roll Number

                        </label>

                        <input

                            id="student_roll"

                            type="text"

                            name="roll_no"

                            placeholder="Enter roll number"

                            value={form.roll_no}

                            onChange={handleChange}

                            disabled={saving}

                            required

                        />

                    </div>


                    {/* DEPARTMENT */}

                    <div className="student-form-group">

                        <label htmlFor="student_department">

                            Department

                        </label>

                        <ResponsiveSelect

                            id="student_department"

                            name="department"

                            value={form.department}

                            onChange={handleChange}

                            disabled={saving}

                            required

                        >

                            <option value="">

                                Select Department

                            </option>

                            <option value="CSE">

                                Computer Science Engineering

                            </option>

                            <option value="AI/ML">

                                Artificial Intelligence & ML

                            </option>

                            <option value="IT">

                                Information Technology

                            </option>

                            <option value="ECE">

                                Electronics & Communication

                            </option>

                            <option value="EE">

                                Electrical Engineering

                            </option>

                            <option value="Mechanical">

                                Mechanical Engineering

                            </option>

                            <option value="Civil">

                                Civil Engineering

                            </option>

                            <option value="Other">

                                Other

                            </option>

                        </ResponsiveSelect>

                    </div>


                    {/* REGISTER BUTTON */}

                    <button

                        type="submit"

                        className="student-register-button"

                        disabled={saving}

                    >

                        {saving

                            ? <LoaderCircle

                                size={19}

                                className="auth-spinner"

                              />

                            : <UserPlus size={19} />
                        }

                        {saving

                            ? "Registering..."

                            : "Register Student"
                        }

                    </button>

                </form>


                {/* SUCCESS MESSAGE */}

                {message && (

                    <div className="student-success">

                        <CheckCircle size={20} />

                        <span>{message}</span>

                    </div>

                )}


                {/* ERROR MESSAGE */}

                {error && (

                    <div className="student-error">

                        <AlertCircle size={20} />

                        <span>{error}</span>

                    </div>

                )}

            </div>


            {/* =================================
                REGISTERED STUDENTS TABLE
            ================================= */}

            <div className="student-panel">

                <div className="student-panel-header">

                    <div>

                        <h2>

                            <Users size={23} />

                            Registered Students

                        </h2>

                        <p>

                            Manage student profiles,
                            face enrollment, invitations
                            and attendance analytics.

                        </p>

                    </div>


                    <button

                        type="button"

                        className="sa-icon-button"

                        title="Refresh students"

                        disabled={loading}

                        onClick={refreshStudents}

                    >

                        <RefreshCw

                            size={19}

                            className={
                                loading ? "auth-spinner" : ""
                            }

                        />

                    </button>

                </div>


                {/* SEARCH BOX */}

                <div className="student-search">

                    <Search size={19} />

                    <input

                        type="text"

                        placeholder="Search by name, roll number or department..."

                        value={search}

                        onChange={event =>
                            setSearch(event.target.value)
                        }

                    />

                </div>


                {/* LOADING STATE */}

                {loading && (

                    <div className="sa-empty">

                        <LoaderCircle

                            size={35}

                            className="auth-spinner"

                        />

                        <p>Loading students...</p>

                    </div>

                )}


                {/* STUDENT TABLE */}

                {!loading &&
                    filteredStudents.length > 0 && (

                    <div className="student-table-wrapper">

                        <table className="student-table">

                            <thead>

                                <tr>

                                    <th>ID</th>

                                    <th>Student Name</th>

                                    <th>Roll Number</th>

                                    <th>Department</th>

                                    <th>Face Samples</th>

                                    <th>Status</th>

                                    <th>Actions</th>

                                </tr>

                            </thead>


                            <tbody>

                                {filteredStudents.map(

                                    student => {

                                        const faceSamples =

                                            Number(
                                                student.face_samples || 0
                                            );


                                        const enrolled =

                                            faceSamples >= 5;


                                        return (

                                            <tr
                                                key={student.student_id}
                                            >

                                                {/* STUDENT ID */}

                                                <td>

                                                    {student.student_id}

                                                </td>


                                                {/* NAME */}

                                                <td>

                                                    <strong>

                                                        {student.name}

                                                    </strong>

                                                </td>


                                                {/* ROLL NUMBER */}

                                                <td>

                                                    {student.roll_no}

                                                </td>


                                                {/* DEPARTMENT */}

                                                <td>

                                                    {student.department}

                                                </td>


                                                {/* FACE SAMPLE COUNT */}

                                                <td>

                                                    {faceSamples} / 5

                                                </td>


                                                {/* ENROLLMENT STATUS */}

                                                <td>

                                                    <span

                                                        className={

                                                            enrolled

                                                                ? "portal-present"

                                                                : "portal-other-status"
                                                        }

                                                    >

                                                        {enrolled

                                                            ? "Enrolled"

                                                            : faceSamples > 0

                                                                ? "Partial Enrollment"

                                                                : "Pending"
                                                        }

                                                    </span>

                                                </td>


                                                {/* =====================
                                                    ACTION BUTTONS
                                                ===================== */}

                                                <td>

                                                    <div
                                                        style={{
                                                            display: "flex",
                                                            alignItems: "center",
                                                            flexWrap: "wrap",
                                                            gap: "8px"
                                                        }}
                                                    >


                                                        {/* CAPTURE FACE */}

                                                        <button

                                                            type="button"

                                                            className="enrollment-button primary"

                                                            disabled={

                                                                faceSamples > 0 ||

                                                                selectedStudent !== null
                                                            }

                                                            onClick={() =>

                                                                handleCaptureFace(
                                                                    student
                                                                )
                                                            }

                                                        >

                                                            <ScanFace size={16} />

                                                            {enrolled

                                                                ? "Enrolled"

                                                                : faceSamples > 0

                                                                    ? "Partial Enrollment"

                                                                    : selectedStudent?.student_id ===
                                                                        student.student_id

                                                                        ? "Enrollment Open"

                                                                        : "Capture Face"
                                                            }

                                                        </button>


                                                        {/* INVITATION BUTTON */}

                                                        <button

                                                            type="button"

                                                            className="enrollment-button invitation-action"

                                                            style={{
                                                                margin: 0
                                                            }}

                                                            onClick={() =>

                                                                handleInvitation(
                                                                    student
                                                                )
                                                            }

                                                        >

                                                            <KeyRound size={16} />

                                                            Invitation

                                                        </button>


                                                        {/* ANALYTICS BUTTON */}

                                                        <button

                                                            type="button"

                                                            className="enrollment-button analytics-action"

                                                            style={{
                                                                margin: 0
                                                            }}

                                                            disabled={
                                                                selectedStudent !== null
                                                            }

                                                            onClick={() =>

                                                                handleAnalytics(
                                                                    student
                                                                )
                                                            }

                                                        >

                                                            <BarChart3 size={16} />

                                                            Analytics

                                                        </button>

                                                    </div>

                                                </td>

                                            </tr>
                                        );
                                    }
                                )}

                            </tbody>

                        </table>

                    </div>

                )}


                {/* EMPTY STATE */}

                {!loading &&
                    filteredStudents.length === 0 && (

                    <div className="sa-empty">

                        <Users size={45} />

                        <h3>

                            {search

                                ? "No Matching Students"

                                : "No Students Registered"
                            }

                        </h3>

                        <p>

                            {search

                                ? "Try a different search."

                                : "Register your first student using the form above."
                            }

                        </p>

                    </div>

                )}


                {/* TOTAL RECORDS */}

                <div
                    style={{
                        marginTop: "18px",
                        fontSize: "13px",
                        color: "#64748b"
                    }}
                >

                    Showing {filteredStudents.length}
                    {" "}of {totalStudents} students

                </div>

            </div>

        </div>
    );
}