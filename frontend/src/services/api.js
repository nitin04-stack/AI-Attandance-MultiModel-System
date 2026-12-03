import { API_URL, WEBSOCKET_URL } from "./network";


export const CAMERA_STREAM_URL =
    `${API_URL}/camera/frame`;


// ==========================================
// AUTHENTICATION TOKEN
// ==========================================

let accessToken = null;

export function setAccessToken(token) {

    accessToken = token;
}

export function getAccessToken() {

    return accessToken;
}

export function clearAccessToken() {

    accessToken = null;
}


// ==========================================
// REQUEST HEADERS
// ==========================================

function authHeaders(extraHeaders = {}) {

    const headers = {
        ...extraHeaders
    };

    if (accessToken) {

        headers.Authorization =
            `Bearer ${accessToken}`;
    }

    return headers;
}


// ==========================================
// COMMON GET REQUEST
// ==========================================

async function request(path, signal) {

    const response = await fetch(

        `${API_URL}${path}`,

        {
            signal,
            headers: authHeaders()
        }
    );

    const data = await response.json();

    if (!response.ok) {

        throw new Error(

            typeof data.detail === "string"

                ? data.detail

                : `API Error: ${response.status}`
        );
    }

    return data;
}


// ==========================================
// COMMON POST REQUEST
// ==========================================

async function postRequest(path, body) {

    const response = await fetch(

        `${API_URL}${path}`,

        {
            method: "POST",

            headers: authHeaders({

                "Content-Type": "application/json",

                "X-Session-Control": "local"
            }),

            body: JSON.stringify(body)
        }
    );

    const data = await response.json();

    if (!response.ok) {

        let message = `API Error: ${response.status}`;

        if (Array.isArray(data.detail)) {

            message = data.detail.map(error => {

                const field = error.loc
                    ?.slice(1)
                    .join(".");

                return `${field || "Input"}: ${error.msg}`;

            }).join(" | ");

        } else if (typeof data.detail === "string") {

            message = data.detail;
        }

        throw new Error(message);
    }

    return data;
}


// ==========================================
// AUTHENTICATION API
// ==========================================

export async function loginUser(username, password) {

    const result = await postRequest(

        "/auth/login",

        {
            username,
            password
        }
    );

    setAccessToken(result.access_token);

    return result;
}


export const getCurrentUser = (signal) =>
    request("/auth/me", signal);


export function logoutUser() {

    clearAccessToken();
}


// ==========================================
// ANALYTICS API
// ==========================================

export const getLatestAnalytics = (signal) =>
    request("/realtime/latest", signal);


export const getAttendance = (sessionId, signal) =>
    request(
        `/attendance/summary?session_id=${encodeURIComponent(sessionId)}`,
        signal
    );


export const getSessions = (signal) =>
    request("/analytics/sessions", signal);


export const getTimeline = (sessionId, signal) =>
    request(
        `/analytics/timeline/${encodeURIComponent(sessionId)}`,
        signal
    );


export const getRecommendations = (sessionId, signal) =>
    request(
        `/analytics/recommendations/${encodeURIComponent(sessionId)}`,
        signal
    );


// ==========================================
// SYSTEM HEALTH
// ==========================================

export const getHealth = (signal) =>
    request("/health", signal);


// ==========================================
// CAMERA API
// ==========================================

export const getCameraStatus = (signal) =>
    request("/camera/status", signal);


// ==========================================
// SESSION MANAGEMENT
// ==========================================

export const getSessionStatus = (signal) =>
    request("/session/status", signal);


export const startSession = (selection) =>

    postRequest(

        "/session/start",

        {

            classroom_id: Number(
                selection.classroom_id
            ),

            subject_id: Number(
                selection.subject_id
            )
        }
    );


export const stopSession = () =>
    postRequest("/session/stop", {});


// ==========================================
// STUDENT MANAGEMENT
// ==========================================

export const getStudents = (signal) =>
    request("/students/", signal);


export const registerStudent = (student) =>
    postRequest("/students/register", student);


// ==========================================
// FACE ENROLLMENT
// ==========================================

export const enrollStudent = (
    studentId,
    images,
    consent
) =>

    postRequest(

        `/enrollment/${studentId}`,

        {
            images,
            consent
        }
    );

// ==========================================
// SIGNUP API
// ==========================================

export async function signupUser(details) {

    const result = await postRequest(

        "/auth/signup",

        details
    );

    setAccessToken(result.access_token);

    return result;
}

// ==========================================
// STUDENT INVITATION
// ==========================================

export const generateStudentInvitation = (
    studentId
) =>

    postRequest(

        `/invitations/student/${studentId}`,

        {}
    );

// ==========================================
// STUDENT PORTAL API
// ==========================================

export const getStudentProfile = (signal) =>

    request(
        "/student-portal/profile",
        signal
    );


export const getStudentAttendance = (signal) =>

    request(
        "/student-portal/attendance",
        signal
    );

// ==========================================
// AUTHENTICATED CAMERA FRAME
// ==========================================

export async function getCameraFrame(signal) {

    const response = await fetch(

        `${CAMERA_STREAM_URL}?t=${Date.now()}`,

        {
            cache: "no-store",

            signal,

            headers: authHeaders()
        }
    );

    return response;
}
// ==========================================
// STUDENT ANALYTICS API
// ==========================================

export const getMyAnalytics = (
    days = 30,
    signal
) =>

    request(

        `/student-analytics/me?days=${days}`,

        signal
    );


export const getStudentAnalytics = (
    studentId,
    days = 30,
    signal
) =>

    request(

        `/student-analytics/student/${studentId}?days=${days}`,

        signal
    );

// ==========================================
// AI TEACHING ASSISTANT API
// ==========================================

export const getTeachingStatus = (signal) =>

    request(
        "/teaching/status",
        signal
    );


export const askTeachingAssistant = (
    question,
    sessionId = null
) =>

    postRequest(

        "/teaching/ask",

        {
            question: question,

            session_id: sessionId
        }
    );

// ==========================================
// ACADEMIC MANAGEMENT API
// ==========================================

export const getSubjects = (signal) =>

    request(
        "/academic/subjects",
        signal
    );


export const createSubject = (details) =>

    postRequest(
        "/academic/subjects",
        details
    );


export const getClassrooms = (signal) =>

    request(
        "/academic/classrooms",
        signal
    );


export const createClassroom = (details) =>

    postRequest(
        "/academic/classrooms",
        details
    );


export const getClassroomDetails = (
    classroomId,
    signal
) =>

    request(
        `/academic/classrooms/${classroomId}`,
        signal
    );


export const assignClassroomStudents = (
    classroomId,
    studentIds
) =>

    postRequest(

        `/academic/classrooms/${classroomId}/students`,

        {
            student_ids: studentIds
        }
    );


export const assignClassroomSubject = (
    classroomId,
    subjectId
) =>

    postRequest(

        `/academic/classrooms/${classroomId}/subjects`,

        {
            subject_id: subjectId
        }
    );

// ==========================================
// ATTENDANCE REVIEW API
// ==========================================

export const getReviewSessions = (signal) =>

    request(
        "/attendance-review/sessions",
        signal
    );


export const getReviewDetails = (
    sessionId,
    signal
) =>

    request(

        `/attendance-review/sessions/${sessionId}`,

        signal
    );


export const finalizeAttendance = (
    sessionId,
    records
) =>

    postRequest(

        `/attendance-review/sessions/${sessionId}/finalize`,

        {
            records: records
        }
    );

// ==========================================
// VERIFIED STUDENT ATTENDANCE
// ==========================================

export const getMyVerifiedAttendance = (
    signal
) =>

    request(

        "/verified-attendance/me",

        signal
    );

// ==========================================
// ATTENDANCE REPORT DOWNLOAD
// ==========================================

export async function downloadAttendanceReport(
    filters = {}
) {

    const params = new URLSearchParams();

    Object.entries(filters).forEach(

        ([key, value]) => {

            if (

                value !== undefined &&

                value !== null &&

                value !== ""

            ) {

                params.append(
                    key,
                    String(value)
                );
            }
        }
    );


    const response = await fetch(

        `${API_URL}/reports/download?${params}`,

        {

            method: "GET",

            headers: authHeaders(),

            cache: "no-store"
        }
    );


    if (!response.ok) {

        const data = await response.json()
            .catch(() => ({}));

        throw new Error(

            typeof data.detail === "string"

                ? data.detail

                : "Unable to download attendance report"
        );
    }


    const blob = await response.blob();

    const url = URL.createObjectURL(blob);

    const link = document.createElement("a");


    link.href = url;

    link.download =

        `attendance_${filters.report_type || "summary"}`

        + `.${filters.file_format || "pdf"}`;


    document.body.appendChild(link);


    try {

        link.click();

    } finally {

        link.remove();

        setTimeout(
            () => URL.revokeObjectURL(url),
            1000
        );
    }
}


export { WEBSOCKET_URL };
