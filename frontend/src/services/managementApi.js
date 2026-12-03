import { API_URL } from "./network";
import { getAccessToken } from "./api";



async function request(
    path,
    method = "GET",
    body = undefined,
    signal = undefined
) {

    const token = getAccessToken();

    const response = await fetch(

        `${API_URL}${path}`,

        {
            method,

            signal,

            cache: "no-store",

            headers: {

                "Content-Type":
                    "application/json",

                "X-Session-Control":
                    "local",

                Authorization:
                    `Bearer ${token || ""}`
            },

            body:
                body === undefined

                    ? undefined

                    : JSON.stringify(body)
        }
    );


    const result = await response.json()
        .catch(() => ({}));


    if (!response.ok) {

        throw new Error(

            typeof result.detail === "string"

                ? result.detail

                : "Request failed"
        );
    }

    return result;
}


export const updateSubject = (id, data) =>

    request(
        `/academic-edit/subjects/${id}/update`,
        "POST",
        data
    );


export const deleteSubject = id =>

    request(
        `/academic-edit/subjects/${id}/delete`,
        "POST",
        {}
    );


export const updateClassroom = (id, data) =>

    request(
        `/academic-edit/classrooms/${id}/update`,
        "POST",
        data
    );


export const deleteClassroom = id =>

    request(
        `/academic-edit/classrooms/${id}/delete`,
        "POST",
        {}
    );


export const removeClassroomStudent = (
    classroomId,
    studentId
) =>

    request(
        `/academic-edit/classrooms/${classroomId}/students/${studentId}/remove`,
        "POST",
        {}
    );


export const removeClassroomSubject = (
    classroomId,
    subjectId
) =>

    request(
        `/academic-edit/classrooms/${classroomId}/subjects/${subjectId}/remove`,
        "POST",
        {}
    );


export const transferStudent = data =>

    request(
        "/academic-edit/students/transfer",
        "POST",
        data
    );


export const correctAttendance = (
    sessionId,
    data
) =>

    request(
        `/attendance-correction/${sessionId}`,
        "POST",
        data
    );


export const getCorrectionHistory = (
    sessionId,
    signal
) =>

    request(
        `/attendance-correction/${sessionId}/history`,
        "GET",
        undefined,
        signal
    );