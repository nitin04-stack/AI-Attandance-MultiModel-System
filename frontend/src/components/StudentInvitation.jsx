import { useState } from "react";

import {
    KeyRound,
    Copy,
    CheckCircle,
    X,
    Clock
} from "lucide-react";

import {
    generateStudentInvitation
} from "../services/api";


export default function StudentInvitation({
    student,
    onClose
}) {

    const [invitation, setInvitation] =
        useState(null);

    const [loading, setLoading] =
        useState(false);

    const [copied, setCopied] =
        useState(false);

    const [error, setError] =
        useState("");


    async function handleGenerate() {

        setLoading(true);

        setError("");

        setCopied(false);

        try {

            const result =
                await generateStudentInvitation(
                    student.student_id
                );

            setInvitation(result);

        } catch (err) {

            setError(err.message);

        } finally {

            setLoading(false);
        }
    }


    async function handleCopy() {

        try {

            await navigator.clipboard.writeText(
                invitation.invitation_code
            );

            setCopied(true);

        } catch {

            setError(
                "Copy failed. Select and copy the code manually."
            );
        }
    }


    return (

        <div className="invitation-overlay">

            <div className="invitation-modal">

                <div className="invitation-heading">

                    <KeyRound size={26} />

                    <h2>Student Invitation</h2>

                    <button
                        type="button"
                        disabled={loading}
                        onClick={onClose}
                    >

                        <X size={22} />

                    </button>

                </div>


                <div className="invitation-student">

                    <h3>{student.name}</h3>

                    <p>Roll Number: {student.roll_no}</p>

                    <p>Department: {student.department}</p>

                </div>


                {!invitation && (

                    <>

                        <p className="invitation-description">

                            Generate a secure, one-time
                            invitation for student signup.

                            Any previous unused invitation
                            will become invalid.

                        </p>

                        <button

                            type="button"

                            className="invitation-generate"

                            disabled={loading}

                            onClick={handleGenerate}

                        >

                            <KeyRound size={18} />

                            {loading

                                ? "Generating..."

                                : "Generate Invitation"
                            }

                        </button>

                    </>
                )}


                {invitation && (

                    <>

                        <div className="invitation-success">

                            <CheckCircle size={20} />

                            Invitation generated successfully

                        </div>


                        <div className="invitation-code">

                            {invitation.invitation_code}

                        </div>


                        <div className="invitation-validity">

                            <Clock size={18} />

                            Valid for 24 hours

                        </div>


                        <p className="invitation-description">

                            Share this code privately with
                            the student. It can be used
                            only once.

                        </p>


                        <button

                            type="button"

                            className="invitation-generate"

                            onClick={handleCopy}

                        >

                            {copied

                                ? <CheckCircle size={18} />

                                : <Copy size={18} />
                            }

                            {copied

                                ? "Copied"

                                : "Copy Invitation"
                            }

                        </button>

                    </>
                )}


                {error && (

                    <div className="notice">

                        {error}

                    </div>
                )}

            </div>

        </div>
    );
}