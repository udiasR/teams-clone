import { useEffect, useRef, useState } from "react";
import type { WSMessage } from "../types";

/**
 * Opens a WebSocket for one channel. The server authenticates it with the
 * JWT access token and sends an event whenever a message is created,
 * updated or deleted; `onEvent` is called for each one.
 */
export function useWebSocket(
  channelId: number | null,
  onEvent?: (event: WSMessage) => void
) {
  const ws = useRef<WebSocket | null>(null);
  const handler = useRef(onEvent);
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    handler.current = onEvent;
  }, [onEvent]);

  useEffect(() => {
    if (!channelId) return;

    const token = localStorage.getItem("access_token") ?? "";
    const scheme = window.location.protocol === "https:" ? "wss" : "ws";
    const url = `${scheme}://${window.location.host}/ws/chat/${channelId}/?token=${encodeURIComponent(token)}`;
    const socket = new WebSocket(url);
    ws.current = socket;

    socket.onopen = () => setConnected(true);
    socket.onclose = () => setConnected(false);

    socket.onmessage = (event) => {
      try {
        const data: WSMessage = JSON.parse(event.data);
        if (data.type === "chat") handler.current?.(data);
      } catch {
        // ignore malformed frames
      }
    };

    return () => {
      socket.close();
      setConnected(false);
    };
  }, [channelId]);

  return { connected };
}
