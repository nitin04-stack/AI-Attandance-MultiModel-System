import { useEffect, useRef, useState } from "react";

import {
    Video,
    VideoOff,
    RefreshCw
} from "lucide-react";

import {
    getCameraFrame
} from "../services/api";


export default function LiveCamera({ running }) {

    const canvasRef = useRef(null);

    const [hasFrame, setHasFrame] = useState(false);

    const [retry, setRetry] = useState(0);

    const [error, setError] = useState("");


    useEffect(() => {

        setHasFrame(false);

        setError("");

        if (!running) return;

        let disposed = false;

        let timer;

        let receivedFrame = false;

        let lastFrameTime = 0;

        let authorizationFailed = false;

        const controller = new AbortController();


        async function loadFrame() {

            try {

                const response = await getCameraFrame(

                    controller.signal
                );

                if (disposed) return;


                // Authentication failure

                if (
                    response.status === 401 ||
                    response.status === 403
                ) {

                    authorizationFailed = true;

                    setHasFrame(false);

                    setError(
                        "Camera access denied. Please login again."
                    );

                    return;
                }


                // Render received JPEG frame

                if (response.ok) {

                    const blob = await response.blob();

                    const bitmap =
                        await createImageBitmap(blob);

                    try {

                        if (disposed) return;

                        const canvas = canvasRef.current;

                        if (canvas) {

                            if (
                                canvas.width !== bitmap.width ||
                                canvas.height !== bitmap.height
                            ) {

                                canvas.width = bitmap.width;

                                canvas.height = bitmap.height;
                            }

                            const context =
                                canvas.getContext("2d");

                            if (context) {

                                context.drawImage(
                                    bitmap,
                                    0,
                                    0
                                );

                                lastFrameTime = Date.now();

                                if (!receivedFrame) {

                                    receivedFrame = true;

                                    setHasFrame(true);

                                    setError("");
                                }
                            }
                        }

                    } finally {

                        bitmap.close();
                    }
                }

            } catch (err) {

                if (
                    !disposed &&
                    err.name !== "AbortError"
                ) {

                    console.debug(
                        "Waiting for camera frame"
                    );
                }

            } finally {

                if (!disposed && !authorizationFailed) {

                    if (
                        receivedFrame &&
                        Date.now() - lastFrameTime > 5000
                    ) {

                        receivedFrame = false;

                        setHasFrame(false);
                    }

                    timer = setTimeout(

                        loadFrame,

                        receivedFrame ? 40 : 1500
                    );
                }
            }
        }


        loadFrame();


        return () => {

            disposed = true;

            clearTimeout(timer);

            controller.abort();
        };

    }, [running, retry]);


    const cameraActive = running && hasFrame;


    return (

        <div className="live-camera">

            <div className="camera-header">

                <div>

                    <Video size={20} />

                    <span>Classroom Camera</span>

                </div>

                <span className="camera-live-status">

                    {error

                        ? "ACCESS DENIED"

                        : cameraActive

                            ? "LIVE"

                            : running

                                ? "INITIALIZING"

                                : "STANDBY"
                    }

                </span>

            </div>


            <div
                style={{
                    position: "relative",
                    width: "100%",
                    aspectRatio: "16 / 9",
                    background: "#101827",
                    overflow: "hidden"
                }}
            >

                <canvas

                    ref={canvasRef}

                    style={{
                        width: "100%",
                        height: "100%",
                        objectFit: "contain",
                        display: "block",
                        visibility: cameraActive
                            ? "visible"
                            : "hidden"
                    }}

                />


                {!cameraActive && (

                    <div
                        className="camera-placeholder"
                        style={{
                            position: "absolute",
                            inset: 0,
                            minHeight: 0
                        }}
                    >

                        <VideoOff size={55} />

                        <h3>

                            {error

                                ? "Camera Access Denied"

                                : running

                                    ? "Initializing Camera"

                                    : "Camera Standby"
                            }

                        </h3>

                        <p>

                            {error ||

                                (running

                                    ? "Initializing AI models and waiting for camera frames..."

                                    : "Start a session to enable camera")
                            }

                        </p>

                        {running && !error && (

                            <p style={{
                                fontSize: "12px",
                                color: "#94a3b8"
                            }}>

                                Loading DeepFace VGG-Face,
                                MediaPipe and audio modules.

                            </p>
                        )}

                    </div>
                )}

            </div>


            <div className="camera-footer">

                <span>

                    OpenCV · DeepFace VGG-Face

                </span>

                <button

                    type="button"

                    disabled={!running}

                    onClick={() => {

                        setHasFrame(false);

                        setError("");

                        setRetry(
                            previous => previous + 1
                        );
                    }}
                >

                    <RefreshCw size={16} />

                    Reconnect

                </button>

            </div>

        </div>
    );
}