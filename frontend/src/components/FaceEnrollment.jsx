import { useEffect, useRef, useState } from "react";

import {
    Camera,
    CameraOff,
    ScanFace,
    CheckCircle,
    RefreshCw,
    X,
    Save
} from "lucide-react";

import {
    enrollStudent
} from "../services/api";


export default function FaceEnrollment({

    student,

    onClose,

    onSuccess

}) {

    const videoRef = useRef(null);

    const streamRef = useRef(null);

    const mountedRef = useRef(false);

    const [cameraActive, setCameraActive] =
        useState(false);

    const [starting, setStarting] =
        useState(false);

    const [consent, setConsent] =
        useState(false);

    const [samples, setSamples] =
        useState([]);

    const [saving, setSaving] =
        useState(false);

    const [error, setError] =
        useState("");


    const instructions = [

        "Look straight at the camera",

        "Turn slightly to your left",

        "Turn slightly to your right",

        "Look slightly upward",

        "Look straight with a natural expression"
    ];


    useEffect(() => {

        mountedRef.current = true;

        return () => {

            mountedRef.current = false;

            streamRef.current
                ?.getTracks()
                .forEach(track => track.stop());

            streamRef.current = null;
        };

    }, []);


    async function startCamera() {

        if (!consent || starting || cameraActive)
            return;

        setError("");

        setStarting(true);

        try {

            const stream =
                await navigator.mediaDevices.getUserMedia({

                    video: {

                        width: { ideal: 640 },

                        height: { ideal: 480 },

                        frameRate: { ideal: 30 }
                    },

                    audio: false
                });

            if (!mountedRef.current) {

                stream.getTracks().forEach(
                    track => track.stop()
                );

                return;
            }

            streamRef.current = stream;

            videoRef.current.srcObject = stream;

            await videoRef.current.play();

            if (mountedRef.current) {
                setCameraActive(true);
            }

        } catch (err) {

            streamRef.current
                ?.getTracks()
                .forEach(track => track.stop());

            streamRef.current = null;

            if (mountedRef.current) {

                setError(
                    "Unable to open webcam. Stop the live attendance session and check camera permission."
                );
            }

        } finally {

            if (mountedRef.current) {
                setStarting(false);
            }
        }
    }


    function stopCamera() {

        streamRef.current
            ?.getTracks()
            .forEach(track => track.stop());

        streamRef.current = null;

        if (videoRef.current) {

            videoRef.current.srcObject = null;
        }

        setCameraActive(false);
    }


    function captureSample() {

        const video = videoRef.current;

        if (
            !cameraActive ||
            !video ||
            !video.videoWidth ||
            video.readyState < 2 ||
            samples.length >= 5
        ) {
            return;
        }

        const canvas =
            document.createElement("canvas");

        const width = Math.min(
            video.videoWidth,
            640
        );

        canvas.width = width;

        canvas.height = Math.round(
            video.videoHeight * width
            / video.videoWidth
        );

        const context = canvas.getContext("2d");

        context.drawImage(
            video,
            0,
            0,
            canvas.width,
            canvas.height
        );

        const image =
            canvas.toDataURL("image/jpeg", 0.9);

        setSamples(previous => [

            ...previous,

            image
        ].slice(0, 5));

        setError("");
    }


    function resetSamples() {

        setSamples([]);

        setError("");
    }


    async function saveEnrollment() {

        if (samples.length !== 5 || !consent)
            return;

        setSaving(true);

        setError("");

        try {

            const result = await enrollStudent(

                student.student_id,

                samples,

                consent
            );

            stopCamera();

            await onSuccess(result);

        } catch (err) {

            if (mountedRef.current) {

                setError(err.message);
            }

        } finally {

            if (mountedRef.current) {

                setSaving(false);
            }
        }
    }


    return (

        <div className="panel face-enrollment">

            <div className="panel-heading">

                <div>

                    <h3>Face Enrollment</h3>

                    <p>
                        {student.name} — {student.roll_no}
                    </p>

                </div>

                <button

                    className="enrollment-button"

                    disabled={saving}

                    onClick={onClose}

                >

                    <X size={18} />

                    Close

                </button>

            </div>


            <label className="consent-box">

                <input

                    type="checkbox"

                    checked={consent}

                    disabled={saving || starting}

                    onChange={event => {

                        const checked =
                            event.target.checked;

                        setConsent(checked);

                        if (!checked) {

                            stopCamera();

                            setSamples([]);
                        }
                    }}

                />

                The student has voluntarily agreed to
                local facial recognition enrollment
                for attendance.

            </label>


            <div className="enrollment-video">

                <video

                    ref={videoRef}

                    autoPlay

                    playsInline

                    muted

                    style={{

                        display: cameraActive
                            ? "block"
                            : "none"
                    }}

                />

                {!cameraActive && (

                    <div className="enrollment-placeholder">

                        <CameraOff size={48} />

                        <h3>Camera Standby</h3>

                        <p>
                            Open webcam to collect face samples
                        </p>

                    </div>
                )}

            </div>


            <div className="capture-instruction">

                <ScanFace size={22} />

                {samples.length < 5

                    ? instructions[samples.length]

                    : "All five samples captured"
                }

            </div>


            <div className="enrollment-progress">

                <span>

                    Face Samples: {samples.length} / 5

                </span>

                <progress

                    value={samples.length}

                    max={5}

                />

            </div>


            <div className="face-sample-grid">

                {Array.from({ length: 5 }, (_, index) => (

                    <div

                        className="face-sample"

                        key={index}

                    >

                        {samples[index] ? (

                            <img

                                src={samples[index]}

                                alt={`Sample ${index + 1}`}

                            />

                        ) : (

                            <ScanFace size={27} />
                        )}

                        <span>

                            Sample {index + 1}

                        </span>

                    </div>
                ))}

            </div>


            <div className="enrollment-actions">

                <button

                    className="enrollment-button"

                    onClick={startCamera}

                    disabled={
                        !consent ||
                        cameraActive ||
                        starting ||
                        saving
                    }

                >

                    <Camera size={18} />

                    {starting
                        ? "Opening..."
                        : "Open Camera"}

                </button>


                <button

                    className="enrollment-button primary"

                    onClick={captureSample}

                    disabled={
                        !cameraActive ||
                        samples.length >= 5 ||
                        saving
                    }

                >

                    <ScanFace size={18} />

                    Capture Sample

                </button>


                <button

                    className="enrollment-button"

                    onClick={resetSamples}

                    disabled={saving}

                >

                    <RefreshCw size={18} />

                    Reset

                </button>


                <button

                    className="enrollment-button"

                    onClick={stopCamera}

                    disabled={!cameraActive || saving}

                >

                    <CameraOff size={18} />

                    Stop Camera

                </button>


                <button

                    className="enrollment-button success"

                    onClick={saveEnrollment}

                    disabled={
                        samples.length !== 5 ||
                        !consent ||
                        saving
                    }

                >

                    <Save size={18} />

                    {saving
                        ? "Saving..."
                        : "Save Enrollment"}

                </button>

            </div>


            {samples.length === 5 && !error && (

                <div className="registration-success">

                    <CheckCircle size={18} />

                    Five samples ready for server validation.

                </div>
            )}


            {error && (

                <div className="notice">

                    {error}

                </div>
            )}

        </div>
    );
}