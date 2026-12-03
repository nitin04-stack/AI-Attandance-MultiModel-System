import { useEffect, useState, useRef } from "react";

import {
    Play,
    Square,
    Video,
    School,
    BookOpen,
    Users,
    Clock,
    AlertCircle,
    CheckCircle,
    LoaderCircle
} from "lucide-react";

import {
    getSessionStatus,
    startSession,
    stopSession
} from "../services/api";

import LiveCamera from "./LiveCamera";

import SessionSelector from "./SessionSelector";

import "./SessionControls.css";


export default function SessionControls() {

    const [status, setStatus] =
        useState(null);

    const [selection, setSelection] =
        useState(null);

    const [loading, setLoading] =
        useState(false);

    const [error, setError] =
        useState("");

    const [statusError, setStatusError] =
        useState("");

    const actionLock = useRef(false);


    // ======================================
    // LOAD CURRENT SESSION STATUS
    // ======================================

    useEffect(() => {

        let disposed = false;

        let timer = null;

        const controller = new AbortController();


        async function loadStatus() {

            try {

                if (!actionLock.current) {

                    const result = await getSessionStatus(
                        controller.signal
                    );

                    if (
                        !disposed &&
                        !actionLock.current
                    ) {

                        setStatus(result);

                        setStatusError("");
                    }
                }

            } catch (err) {

                if (
                    !disposed &&
                    err.name !== "AbortError"
                ) {

                    setStatusError(err.message);
                }

            } finally {

                if (!disposed) {

                    timer = setTimeout(
                        loadStatus,
                        2000
                    );
                }
            }
        }


        loadStatus();


        return () => {

            disposed = true;

            clearTimeout(timer);

            controller.abort();
        };

    }, []);


    const running = Boolean(status?.running);

    const stopping = Boolean(status?.stopping);

    const ready = Boolean(status?.ready);

    const blocked = Boolean(
        status?.owned_by_other_teacher
    );

    const activeSession = status?.session;

    const previousSession = status?.last_session;


    // ======================================
    // START SESSION
    // ======================================

    async function handleStart() {

        if (
            actionLock.current ||
            running ||
            !selection ||
            !status ||
            statusError
        ) return;

        actionLock.current = true;

        setLoading(true);

        setError("");

        try {

            const result = await startSession(
                selection
            );

            setStatus(result);

        } catch (err) {

            setError(err.message);

        } finally {

            actionLock.current = false;

            setLoading(false);
        }
    }


    // ======================================
    // STOP SESSION
    // ======================================

    async function handleStop() {

        if (
            actionLock.current ||
            !running ||
            stopping ||
            blocked
        ) return;

        actionLock.current = true;

        setLoading(true);

        setError("");

        try {

            const result = await stopSession();

            setStatus(result);

        } catch (err) {

            setError(err.message);

        } finally {

            actionLock.current = false;

            setLoading(false);
        }
    }


    // ======================================
    // SESSION STATUS LABEL
    // ======================================

    const statusLabel = !status

        ? "Connecting"

        : blocked

            ? "Camera In Use"

            : stopping

                ? "Stopping"

                : running

                    ? ready

                        ? "Live"

                        : "Initializing"

                    : "Standby";


    // ======================================
    // SESSION CONTROL UI
    // ======================================

    return (

        <div className="academic-live-session">

            <div className="als-header">

                <div>

                    <h2>

                        <Video size={25} />

                        Live Classroom Session

                    </h2>

                    <p>

                        Subject-wise attendance
                        and classroom analytics.

                    </p>

                </div>


                <span className={

                    `als-status ${
                        ready && !stopping
                            ? "als-status-live"
                            : "als-status-idle"
                    }`
                }>

                    {statusLabel}

                </span>

            </div>


            {/* CLASSROOM AND SUBJECT SELECTION */}

            <SessionSelector

                disabled={
                    running ||
                    loading ||
                    !status ||
                    Boolean(statusError)
                }

                onSelectionChange={setSelection}

            />


            {/* SESSION CONTROLS */}

            <div className="als-control-card">

                <h3>Session Controls</h3>


                {activeSession && (

                    <div className="als-session-details">

                        <div>

                            <School size={21} />

                            <span>

                                <small>Classroom</small>

                                <strong>

                                    {activeSession.classroom_name}

                                </strong>

                            </span>

                        </div>


                        <div>

                            <BookOpen size={21} />

                            <span>

                                <small>Subject</small>

                                <strong>

                                    {activeSession.subject_name}

                                </strong>

                            </span>

                        </div>


                        <div>

                            <Users size={21} />

                            <span>

                                <small>Assigned Students</small>

                                <strong>

                                    {activeSession.student_ids?.length || 0}

                                </strong>

                            </span>

                        </div>

                    </div>

                )}


                <div className="als-buttons">

                    <button

                        type="button"

                        className="als-start"

                        disabled={

                            running ||

                            loading ||

                            !status ||

                            !selection ||

                            Boolean(statusError)
                        }

                        onClick={handleStart}

                    >

                        {loading && !running

                            ? <LoaderCircle

                                size={19}

                                className="auth-spinner"

                              />

                            : <Play size={19} />
                        }

                        {loading && !running

                            ? "Starting..."

                            : "Start Session"
                        }

                    </button>


                    <button

                        type="button"

                        className="als-stop"

                        disabled={

                            !running ||

                            loading ||

                            stopping ||

                            blocked
                        }

                        onClick={handleStop}

                    >

                        {stopping

                            ? <LoaderCircle

                                size={19}

                                className="auth-spinner"

                              />

                            : <Square size={19} />
                        }

                        {stopping

                            ? "Stopping..."

                            : "Stop Session"
                        }

                    </button>

                </div>


                {!running && !selection && (

                    <p className="als-hint">

                        Select a classroom and subject
                        to enable Start Session.

                    </p>

                )}


                {running &&
                    !ready &&
                    !stopping &&
                    !blocked && (

                    <p className="als-hint">

                        Initializing camera and AI models...

                    </p>

                )}


                {stopping && !blocked && (

                    <p className="als-hint">

                        Saving attendance records
                        and releasing camera resources...

                    </p>

                )}


                {blocked && (

                    <div className="als-error">

                        <AlertCircle size={20} />

                        Another teacher is currently
                        using the classroom camera.

                    </div>

                )}


                {(error || statusError) && (

                    <div className="als-error">

                        <AlertCircle size={20} />

                        {error || statusError}

                    </div>

                )}

            </div>


            {/* LAST SESSION RESULT */}

            {!running && previousSession && (

                <div className={

                    previousSession.status === "failed"

                        ? "als-error"

                        : "als-review"
                }>

                    {previousSession.status === "failed"

                        ? <AlertCircle size={24} />

                        : <CheckCircle size={24} />
                    }


                    <div>

                        <strong>

                            {previousSession.status === "failed"

                                ? "Session Failed"

                                : "Session Ended — Pending Review"
                            }

                        </strong>

                        <p>

                            {previousSession.classroom_name}

                            {" · "}

                            {previousSession.subject_name}

                        </p>

                        <small>

                            {previousSession.status === "failed"

                                ? "Check backend logs before retrying."

                                : "Attendance requires teacher review before finalization."
                            }

                        </small>

                    </div>

                </div>

            )}


            {/* LIVE CAMERA */}

            <LiveCamera

                key={status?.pid ?? "idle"}

                running={

                    running &&

                    !stopping &&

                    !blocked
                }

            />


            {/* INFORMATION NOTE */}

            <div className="als-footer">

                <Clock size={17} />

                Attendance records are linked
                to the selected classroom and subject.
                Missing detection is not automatic absence.

            </div>

        </div>
    );
}