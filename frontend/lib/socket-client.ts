// frontend/lib/socket-client.ts
import { io, Socket } from "socket.io-client";

let socket: Socket | null = null;

export function getSocket(): Socket {
  if (socket) return socket;
  const url = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
  socket = io(url, {
    path: "/socket.io",
    withCredentials: true,
    transports: ["websocket", "polling"],
    reconnection: true,
    reconnectionAttempts: Infinity,
    reconnectionDelay: 500,
    reconnectionDelayMax: 5000,
    timeout: 20000,
  });
  socket.on("connect", () => console.log("socket connected", socket?.id));
  socket.on("disconnect", (reason) => console.log("socket disconnected", reason));
  socket.on("connect_error", (err) => console.warn("socket connect_error", err.message));
  return socket;
}

export function disconnectSocket() {
  if (socket) {
    socket.disconnect();
    socket = null;
  }
}
