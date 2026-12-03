import ResponsiveSelect from "./ResponsiveSelect";

import { useEffect, useState, useRef } from "react";

import {
    BookOpen,
    School,
    Users,
    Plus,
    Pencil,
    Trash2,
    RefreshCw,
    ArrowRightLeft
} from "lucide-react";

import {
    getSubjects,
    getClassrooms,
    getStudents,
    createSubject,
    createClassroom,
    getClassroomDetails,
    assignClassroomStudents,
    assignClassroomSubject
} from "../services/api";

import {
    updateSubject,
    deleteSubject,
    updateClassroom,
    deleteClassroom,
    removeClassroomStudent,
    removeClassroomSubject,
    transferStudent
} from "../services/managementApi";

import "./ClassroomManagement.css";
import "./Management.css";


const emptySubject = {
    subject_name: "",
    subject_code: "",
    department: "CSE",
    semester: 5
};


const emptyClassroom = {
    classroom_name: "",
    department: "CSE",
    semester: 5,
    section: "A"
};


export default function ClassroomManagement() {

    const [subjects, setSubjects] = useState([]);
    const [classrooms, setClassrooms] = useState([]);
    const [students, setStudents] = useState([]);

    const [subjectForm, setSubjectForm] =
        useState(emptySubject);

    const [classroomForm, setClassroomForm] =
        useState(emptyClassroom);

    const [editSubjectId, setEditSubjectId] =
        useState(null);

    const [editClassroomId, setEditClassroomId] =
        useState(null);

    const [selectedClassroom, setSelectedClassroom] =
        useState("");

    const [details, setDetails] = useState(null);

    const [selectedStudents, setSelectedStudents] =
        useState([]);

    const [selectedSubject, setSelectedSubject] =
        useState("");

    const [loading, setLoading] = useState(true);

    const [busy, setBusy] = useState(false);

    const [message, setMessage] = useState("");

    const [error, setError] = useState("");

    const [refreshKey, setRefreshKey] =
        useState(0);

    const [transfer, setTransfer] = useState(null);

    const actionLock = useRef(false);


    useEffect(() => {

        const controller = new AbortController();

        let active = true;

        setLoading(true);

        Promise.all([

            getSubjects(controller.signal),

            getClassrooms(controller.signal),

            getStudents(controller.signal)

        ]).then(([a, b, c]) => {

            if (!active) return;

            setSubjects(a.subjects || []);

            setClassrooms(b.classrooms || []);

            setStudents(c.students || []);

        }).catch(err => {

            if (
                active &&
                err.name !== "AbortError"
            ) {

                setError(err.message);
            }

        }).finally(() => {

            if (active) setLoading(false);
        });


        return () => {

            active = false;

            controller.abort();
        };

    }, [refreshKey]);


    useEffect(() => {

        setDetails(null);

        setSelectedStudents([]);

        setSelectedSubject("");

        setTransfer(null);

        if (!selectedClassroom) return;

        const controller = new AbortController();

        let active = true;

        getClassroomDetails(
            selectedClassroom,
            controller.signal
        ).then(data => {

            if (active) setDetails(data);

        }).catch(err => {

            if (
                active &&
                err.name !== "AbortError"
            ) {

                setError(err.message);
            }
        });

        return () => {

            active = false;

            controller.abort();
        };

    }, [selectedClassroom, refreshKey]);


    async function perform(action, success) {

        if (actionLock.current) return;

        actionLock.current = true;

        setBusy(true);

        setError("");

        setMessage("");

        try {

            await action();

            setMessage(success);

            setRefreshKey(n => n + 1);

        } catch (err) {

            setError(err.message);

        } finally {

            actionLock.current = false;

            setBusy(false);
        }
    }


    function confirmAction(text, action, success) {

        if (window.confirm(text)) {

            perform(action, success);
        }
    }


    function saveSubject(event) {

        event.preventDefault();

        perform(async () => {

            const data = {
                ...subjectForm,
                semester: Number(subjectForm.semester)
            };

            if (editSubjectId) {

                await updateSubject(editSubjectId, data);

            } else {

                await createSubject(data);
            }

            setSubjectForm({ ...emptySubject });

            setEditSubjectId(null);

        }, "Subject saved successfully");
    }


    function saveClassroom(event) {

        event.preventDefault();

        perform(async () => {

            const data = {
                ...classroomForm,
                semester: Number(classroomForm.semester)
            };

            if (editClassroomId) {

                await updateClassroom(
                    editClassroomId,
                    data
                );

            } else {

                await createClassroom(data);
            }

            setClassroomForm({ ...emptyClassroom });

            setEditClassroomId(null);

        }, "Classroom saved successfully");
    }


    const availableStudents = students.filter(s =>

        details &&

        s.department?.toLowerCase() ===
            details.classroom.department.toLowerCase() &&

        !details.students.some(
            item => item.student_id === s.student_id
        )
    );


    const availableSubjects = subjects.filter(s =>

        details &&

        s.department.toLowerCase() ===
            details.classroom.department.toLowerCase() &&

        s.semester === details.classroom.semester &&

        !details.subjects.some(
            item => item.subject_id === s.subject_id
        )
    );


    const disabled = busy || loading;


    return (

        <div className="ac-container">

            <div className="ac-heading">

                <div>

                    <h2>Classroom Management</h2>

                    <p>
                        Create, edit and manage
                        academic records.
                    </p>

                </div>

                <button
                    className="ac-refresh"
                    disabled={disabled}
                    onClick={() =>
                        setRefreshKey(n => n + 1)
                    }
                >

                    <RefreshCw size={18} />
                    Refresh

                </button>

            </div>


            <div className="ac-stats">

                <div className="ac-card">

                    <BookOpen size={25} />

                    <p>Subjects</p>

                    <h2>{subjects.length}</h2>

                </div>

                <div className="ac-card">

                    <School size={25} />

                    <p>Classrooms</p>

                    <h2>{classrooms.length}</h2>

                </div>

                <div className="ac-card">

                    <Users size={25} />

                    <p>Student Assignments</p>

                    <h2>
                        {classrooms.reduce(
                            (n, c) =>
                                n + Number(c.student_count || 0),
                            0
                        )}
                    </h2>

                </div>

            </div>


            {message && (
                <div className="ac-success">
                    {message}
                </div>
            )}

            {error && (
                <div className="ac-error">
                    {error}
                </div>
            )}


            <div className="ac-form-grid">

                <form
                    className="ac-card ac-form"
                    onSubmit={saveSubject}
                >

                    <h3>

                        {editSubjectId
                            ? "Edit Subject"
                            : "Create Subject"}

                    </h3>

                    <label>Subject Name</label>

                    <input
                        required
                        maxLength={150}
                        value={subjectForm.subject_name}
                        onChange={e =>
                            setSubjectForm({
                                ...subjectForm,
                                subject_name: e.target.value
                            })
                        }
                    />

                    <label>Subject Code</label>

                    <input
                        required
                        maxLength={30}
                        value={subjectForm.subject_code}
                        onChange={e =>
                            setSubjectForm({
                                ...subjectForm,
                                subject_code: e.target.value
                            })
                        }
                    />

                    <label>Department</label>

                    <input
                        required
                        value={subjectForm.department}
                        onChange={e =>
                            setSubjectForm({
                                ...subjectForm,
                                department: e.target.value
                            })
                        }
                    />

                    <label>Semester</label>

                    <input
                        required
                        type="number"
                        min="1"
                        max="8"
                        value={subjectForm.semester}
                        onChange={e =>
                            setSubjectForm({
                                ...subjectForm,
                                semester: e.target.value
                            })
                        }
                    />

                    <button disabled={disabled}>

                        <Plus size={18} />

                        Save Subject

                    </button>

                    {editSubjectId && (

                        <button
                            type="button"
                            onClick={() => {

                                setEditSubjectId(null);

                                setSubjectForm({
                                    ...emptySubject
                                });
                            }}
                        >

                            Cancel Editing

                        </button>
                    )}

                </form>


                <form
                    className="ac-card ac-form"
                    onSubmit={saveClassroom}
                >

                    <h3>

                        {editClassroomId
                            ? "Edit Classroom"
                            : "Create Classroom"}

                    </h3>

                    <label>Classroom Name</label>

                    <input
                        required
                        maxLength={150}
                        value={classroomForm.classroom_name}
                        onChange={e =>
                            setClassroomForm({
                                ...classroomForm,
                                classroom_name: e.target.value
                            })
                        }
                    />

                    <label>Department</label>

                    <input
                        required
                        value={classroomForm.department}
                        onChange={e =>
                            setClassroomForm({
                                ...classroomForm,
                                department: e.target.value
                            })
                        }
                    />

                    <label>Semester</label>

                    <input
                        required
                        type="number"
                        min="1"
                        max="8"
                        value={classroomForm.semester}
                        onChange={e =>
                            setClassroomForm({
                                ...classroomForm,
                                semester: e.target.value
                            })
                        }
                    />

                    <label>Section</label>

                    <input
                        required
                        value={classroomForm.section}
                        onChange={e =>
                            setClassroomForm({
                                ...classroomForm,
                                section: e.target.value
                            })
                        }
                    />

                    <button disabled={disabled}>

                        Save Classroom

                    </button>

                    {editClassroomId && (

                        <button
                            type="button"
                            onClick={() => {

                                setEditClassroomId(null);

                                setClassroomForm({
                                    ...emptyClassroom
                                });
                            }}
                        >

                            Cancel Editing

                        </button>
                    )}

                </form>

            </div>


            <div className="ac-card">

                <h3>Manage Classroom</h3>

                <ResponsiveSelect
                    className="ac-select"
                    value={selectedClassroom}
                    disabled={disabled}
                    onChange={e => {

                        setDetails(null);

                        setSelectedClassroom(
                            e.target.value
                        );
                    }}
                >

                    <option value="">
                        Select Classroom
                    </option>

                    {classrooms.map(c => (

                        <option
                            key={c.classroom_id}
                            value={c.classroom_id}
                        >

                            {c.classroom_name}

                        </option>
                    ))}

                </ResponsiveSelect>


                {details && (

                    <>

                        <div className="ac-class-info">

                            <h3>
                                {details.classroom.classroom_name}
                            </h3>

                            Semester {details.classroom.semester}

                        </div>


                        <h3>Assign Students</h3>

                        <div className="ac-student-list">

                            {availableStudents.map(s => (

                                <label
                                    className="ac-student-option"
                                    key={s.student_id}
                                >

                                    <input
                                        type="checkbox"
                                        disabled={busy}
                                        checked={
                                            selectedStudents.includes(
                                                s.student_id
                                            )
                                        }
                                        onChange={() =>

                                            setSelectedStudents(old =>

                                                old.includes(s.student_id)

                                                    ? old.filter(
                                                        id => id !== s.student_id
                                                    )

                                                    : [...old, s.student_id]
                                            )
                                        }
                                    />

                                    {s.name} — {s.roll_no}

                                </label>
                            ))}

                            {!availableStudents.length && (
                                <p>No unassigned students.</p>
                            )}

                        </div>


                        <button
                            className="ac-primary"
                            disabled={
                                busy ||
                                !selectedStudents.length
                            }
                            onClick={() =>
                                perform(
                                    () => assignClassroomStudents(
                                        selectedClassroom,
                                        selectedStudents
                                    ),
                                    "Students assigned"
                                )
                            }
                        >

                            Assign Students

                        </button>


                        <div className="ac-divider" />


                        <h3>Assign Subject</h3>

                        <ResponsiveSelect
                            className="ac-select"
                            value={selectedSubject}
                            disabled={busy}
                            onChange={e =>
                                setSelectedSubject(e.target.value)
                            }
                        >

                            <option value="">
                                Select Subject
                            </option>

                            {availableSubjects.map(s => (

                                <option
                                    key={s.subject_id}
                                    value={s.subject_id}
                                >

                                    {s.subject_name}

                                </option>
                            ))}

                        </ResponsiveSelect>


                        <button
                            className="ac-primary"
                            disabled={busy || !selectedSubject}
                            onClick={() =>
                                perform(
                                    () => assignClassroomSubject(
                                        selectedClassroom,
                                        Number(selectedSubject)
                                    ),
                                    "Subject assigned"
                                )
                            }
                        >

                            Assign Subject

                        </button>


                        <div className="ac-divider" />


                        <h3>Assigned Students</h3>

                        <div className="ac-table-wrapper">

                            <table className="ac-table">

                                <thead>

                                    <tr>

                                        <th>Name</th>

                                        <th>Roll Number</th>

                                        <th>Actions</th>

                                    </tr>

                                </thead>

                                <tbody>

                                    {details.students.map(s => (

                                        <tr key={s.student_id}>

                                            <td>{s.name}</td>

                                            <td>{s.roll_no}</td>

                                            <td className="mg-actions">

                                                <button
                                                    className="mg-edit"
                                                    disabled={busy}
                                                    onClick={() =>
                                                        setTransfer({
                                                            student_id: s.student_id,
                                                            target_classroom_id: ""
                                                        })
                                                    }
                                                >

                                                    <ArrowRightLeft size={15} />
                                                    Transfer

                                                </button>

                                                <button
                                                    className="mg-delete"
                                                    disabled={busy}
                                                    onClick={() =>
                                                        confirmAction(
                                                            "Remove student from classroom?",
                                                            () => removeClassroomStudent(
                                                                selectedClassroom,
                                                                s.student_id
                                                            ),
                                                            "Student removed"
                                                        )
                                                    }
                                                >

                                                    Remove

                                                </button>

                                            </td>

                                        </tr>
                                    ))}

                                </tbody>

                            </table>

                        </div>


                        {transfer && (

                            <div className="mg-transfer">

                                <h3>Transfer Student</h3>

                                <ResponsiveSelect
                                    className="ac-select"
                                    value={transfer.target_classroom_id}
                                    disabled={busy}
                                    onChange={e =>
                                        setTransfer({
                                            ...transfer,
                                            target_classroom_id:
                                                e.target.value
                                        })
                                    }
                                >

                                    <option value="">
                                        Select target classroom
                                    </option>

                                    {classrooms.filter(c =>

                                        String(c.classroom_id)
                                            !== selectedClassroom &&

                                        c.department.toLowerCase()
                                            === details.classroom.department.toLowerCase()

                                    ).map(c => (

                                        <option
                                            key={c.classroom_id}
                                            value={c.classroom_id}
                                        >

                                            {c.classroom_name}

                                        </option>
                                    ))}

                                </ResponsiveSelect>

                                <button
                                    className="ac-primary"
                                    disabled={
                                        busy ||
                                        !transfer.target_classroom_id
                                    }
                                    onClick={() =>

                                        perform(
                                            () => transferStudent({

                                                student_id:
                                                    transfer.student_id,

                                                source_classroom_id:
                                                    Number(selectedClassroom),

                                                target_classroom_id:
                                                    Number(transfer.target_classroom_id)
                                            }),

                                            "Student transferred"
                                        )
                                    }
                                >

                                    Confirm Transfer

                                </button>

                                <button
                                    className="mg-edit"
                                    onClick={() => setTransfer(null)}
                                >

                                    Cancel

                                </button>

                            </div>
                        )}


                        <div className="ac-divider" />


                        <h3>Assigned Subjects</h3>

                        {details.subjects.map(s => (

                            <div
                                className="mg-list-item"
                                key={s.subject_id}
                            >

                                <span>{s.subject_name}</span>

                                <button
                                    className="mg-delete"
                                    disabled={busy}
                                    onClick={() =>
                                        confirmAction(
                                            "Remove subject assignment?",
                                            () => removeClassroomSubject(
                                                selectedClassroom,
                                                s.subject_id
                                            ),
                                            "Subject removed"
                                        )
                                    }
                                >

                                    Remove

                                </button>

                            </div>
                        ))}

                    </>
                )}

            </div>


            <div className="ac-card">

                <h3>All Subjects</h3>

                <div className="ac-table-wrapper">

                    <table className="ac-table">

                        <thead>

                            <tr>

                                <th>Code</th>

                                <th>Subject</th>

                                <th>Semester</th>

                                <th>Actions</th>

                            </tr>

                        </thead>

                        <tbody>

                            {subjects.map(s => (

                                <tr key={s.subject_id}>

                                    <td>{s.subject_code}</td>

                                    <td>{s.subject_name}</td>

                                    <td>{s.semester}</td>

                                    <td className="mg-actions">

                                        <button
                                            className="mg-edit"
                                            disabled={busy}
                                            onClick={() => {

                                                setEditSubjectId(
                                                    s.subject_id
                                                );

                                                setSubjectForm({

                                                    subject_name: s.subject_name,

                                                    subject_code: s.subject_code,

                                                    department: s.department,

                                                    semester: s.semester
                                                });

                                                window.scrollTo({
                                                    top: 0,
                                                    behavior: "smooth"
                                                });
                                            }}
                                        >

                                            <Pencil size={15} />
                                            Edit

                                        </button>

                                        <button
                                            className="mg-delete"
                                            disabled={busy}
                                            onClick={() =>
                                                confirmAction(
                                                    "Delete this subject?",
                                                    () => deleteSubject(s.subject_id),
                                                    "Subject deleted"
                                                )
                                            }
                                        >

                                            <Trash2 size={15} />
                                            Delete

                                        </button>

                                    </td>

                                </tr>
                            ))}

                        </tbody>

                    </table>

                </div>

            </div>


            <div className="ac-card">

                <h3>All Classrooms</h3>

                <div className="ac-table-wrapper">

                    <table className="ac-table">

                        <thead>

                            <tr>

                                <th>Classroom</th>

                                <th>Semester</th>

                                <th>Students</th>

                                <th>Actions</th>

                            </tr>

                        </thead>

                        <tbody>

                            {classrooms.map(c => (

                                <tr key={c.classroom_id}>

                                    <td>{c.classroom_name}</td>

                                    <td>{c.semester}</td>

                                    <td>{c.student_count}</td>

                                    <td className="mg-actions">

                                        <button
                                            className="mg-edit"
                                            disabled={busy}
                                            onClick={() => {

                                                setEditClassroomId(
                                                    c.classroom_id
                                                );

                                                setClassroomForm({

                                                    classroom_name:
                                                        c.classroom_name,

                                                    department:
                                                        c.department,

                                                    semester:
                                                        c.semester,

                                                    section:
                                                        c.section
                                                });

                                                window.scrollTo({
                                                    top: 0,
                                                    behavior: "smooth"
                                                });
                                            }}
                                        >

                                            <Pencil size={15} />
                                            Edit

                                        </button>

                                        <button
                                            className="mg-delete"
                                            disabled={busy}
                                            onClick={() =>
                                                confirmAction(
                                                    "Delete this classroom?",
                                                    async () => {

                                                        await deleteClassroom(
                                                            c.classroom_id
                                                        );

                                                        if (
                                                            selectedClassroom
                                                            === String(c.classroom_id)
                                                        ) {

                                                            setSelectedClassroom("");
                                                        }
                                                    },
                                                    "Classroom deleted"
                                                )
                                            }
                                        >

                                            <Trash2 size={15} />
                                            Delete

                                        </button>

                                    </td>

                                </tr>
                            ))}

                        </tbody>

                    </table>

                </div>

            </div>

        </div>
    );
}