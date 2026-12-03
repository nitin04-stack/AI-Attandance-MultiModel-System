import ResponsiveSelect from "./ResponsiveSelect";

import { useEffect, useState } from "react";

import {
    School,
    BookOpen,
    Users,
    AlertCircle
} from "lucide-react";

import {
    getClassrooms,
    getClassroomDetails
} from "../services/api";

import "./SessionSelector.css";


export default function SessionSelector({
    disabled = false,
    onSelectionChange
}) {

    const [classrooms, setClassrooms] =
        useState([]);

    const [classroomId, setClassroomId] =
        useState("");

    const [subjectId, setSubjectId] =
        useState("");

    const [details, setDetails] =
        useState(null);

    const [loading, setLoading] =
        useState(true);

    const [detailsLoading, setDetailsLoading] =
        useState(false);

    const [error, setError] =
        useState("");


    // ==========================================
    // LOAD CLASSROOMS
    // ==========================================

    useEffect(() => {

        const controller =
            new AbortController();

        let disposed = false;

        async function loadClassrooms() {

            try {

                const data = await getClassrooms(
                    controller.signal
                );

                if (!disposed) {

                    setClassrooms(
                        data.classrooms || []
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

        loadClassrooms();

        return () => {

            disposed = true;

            controller.abort();
        };

    }, []);


    // ==========================================
    // LOAD CLASSROOM DETAILS
    // ==========================================

    useEffect(() => {

        setDetails(null);

        setSubjectId("");

        setError("");

        if (!classroomId) {

            setDetailsLoading(false);

            return;
        }

        const controller =
            new AbortController();

        let disposed = false;

        setDetailsLoading(true);


        getClassroomDetails(

            classroomId,

            controller.signal

        ).then(data => {

            if (!disposed) {

                setDetails(data);
            }

        }).catch(err => {

            if (
                !disposed &&
                err.name !== "AbortError"
            ) {

                setError(err.message);
            }

        }).finally(() => {

            if (!disposed) {

                setDetailsLoading(false);
            }
        });


        return () => {

            disposed = true;

            controller.abort();
        };

    }, [classroomId]);


    // ==========================================
    // SEND VALID SELECTION TO PARENT
    // ==========================================

    useEffect(() => {

        const validClassroom =

            Number(details?.classroom?.classroom_id)
            === Number(classroomId);

        const validSubject =

            details?.subjects?.some(

                subject =>

                    subject.subject_id ===
                    Number(subjectId)
            );


        if (
            !classroomId ||
            !subjectId ||
            !validClassroom ||
            !validSubject ||
            detailsLoading ||
            !details?.students?.length
        ) {

            onSelectionChange(null);

            return;
        }


        onSelectionChange({

            classroom_id:
                Number(classroomId),

            subject_id:
                Number(subjectId)
        });

    }, [

        classroomId,

        subjectId,

        details,

        detailsLoading,

        onSelectionChange

    ]);


    // ==========================================
    // UI
    // ==========================================

    return (

        <section className="session-selector">

            <div className="ss-heading">

                <School size={25} />

                <div>

                    <h3>
                        Session Configuration
                    </h3>

                    <p>
                        Select classroom and subject
                        before starting the session.
                    </p>

                </div>

            </div>


            <div className="ss-fields">

                <div className="ss-field">

                    <label htmlFor="session-classroom">

                        <School size={17} />

                        Classroom

                    </label>

                    <ResponsiveSelect

                        id="session-classroom"

                        value={classroomId}

                        disabled={
                            disabled || loading
                        }

                        onChange={event => {

                            setDetails(null);

                            setSubjectId("");

                            setClassroomId(
                                event.target.value
                            );
                        }}

                    >

                        <option value="">

                            {loading

                                ? "Loading classrooms..."

                                : "Select Classroom"
                            }

                        </option>

                        {classrooms.map(classroom => (

                            <option

                                key={classroom.classroom_id}

                                value={classroom.classroom_id}

                            >

                                {classroom.classroom_name}

                                {" — Semester "}

                                {classroom.semester}

                            </option>
                        ))}

                    </ResponsiveSelect>

                </div>


                <div className="ss-field">

                    <label htmlFor="session-subject">

                        <BookOpen size={17} />

                        Subject

                    </label>

                    <ResponsiveSelect

                        id="session-subject"

                        value={subjectId}

                        disabled={

                            disabled ||

                            detailsLoading ||

                            !details
                        }

                        onChange={event =>

                            setSubjectId(
                                event.target.value
                            )
                        }

                    >

                        <option value="">

                            {detailsLoading

                                ? "Loading subjects..."

                                : "Select Subject"
                            }

                        </option>

                        {(details?.subjects || []).map(

                            subject => (

                                <option

                                    key={subject.subject_id}

                                    value={subject.subject_id}

                                >

                                    {subject.subject_code}

                                    {" — "}

                                    {subject.subject_name}

                                </option>
                            )
                        )}

                    </ResponsiveSelect>

                </div>

            </div>


            {details && (

                <div className="ss-student-info">

                    <Users size={21} />

                    <div>

                        <strong>

                            {details.students.length}

                            {" assigned students"}

                        </strong>

                        <p>

                            Attendance will be restricted
                            to the selected session roster.

                        </p>

                    </div>

                </div>
            )}


            {!loading && classrooms.length === 0 && (

                <div className="ss-warning">

                    <AlertCircle size={19} />

                    Create a classroom from the
                    Classrooms section first.

                </div>
            )}


            {details &&
                details.subjects.length === 0 && (

                <div className="ss-warning">

                    <AlertCircle size={19} />

                    Assign a subject to this classroom first.

                </div>
            )}


            {details &&
                details.students.length === 0 && (

                <div className="ss-warning">

                    <AlertCircle size={19} />

                    Assign students before starting a session.

                </div>
            )}


            {error && (

                <div className="ss-warning">

                    <AlertCircle size={19} />

                    {error}

                </div>
            )}

        </section>
    );
}