// WebSocket konekcija ka Flask backendu.
// Koristi isti JWT token kao REST pozivi, pa backend zna ko se povezao i koja mu je uloga.
import { io } from "socket.io-client";
import { getToken } from "./api";

// Adresa backenda za WebSocket (čita iz .env ako postoji, inače lokalni backend)
export const WS_URL = import.meta.env.VITE_WS_URL || "http://localhost:5000";

/**
 * Pravi novu WebSocket konekciju sa trenutnim tokenom.
 * Ko je pozove, treba i da je zatvori sa socket.disconnect() (npr. kad se stranica napusti).
 */
export function createSocket() {
  return io(WS_URL, {
    auth: { token: getToken() },
    // Odmah koristimo pravi WebSocket
    transports: ["websocket"],
  });
}