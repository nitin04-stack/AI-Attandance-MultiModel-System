export const API_URL = "/api";

const protocol =
    window.location.protocol === "https:"
        ? "wss:"
        : "ws:";

export const WEBSOCKET_URL =
    `${protocol}//${window.location.host}/api/ws/analytics`;