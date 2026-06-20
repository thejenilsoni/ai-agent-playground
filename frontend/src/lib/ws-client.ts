/** WebSocket client for real-time streaming */

import type { StreamEvent } from "@/types/run";

const WS_URL = process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000";

export type WSEventHandler = (event: StreamEvent) => void;
export type WSErrorHandler = (error: Event) => void;
export type WSCloseHandler = (event: CloseEvent) => void;

export class WebSocketClient {
  private ws: WebSocket | null = null;
  private reconnectAttempts = 0;
  private maxReconnectAttempts = 5;
  private reconnectTimeout: NodeJS.Timeout | null = null;
  private url: string;

  private eventHandler: WSEventHandler | null = null;
  private errorHandler: WSErrorHandler | null = null;
  private closeHandler: WSCloseHandler | null = null;

  constructor() {
    this.url = `${WS_URL}/ws/runs/stream`;
  }

  connect(): Promise<void> {
    return new Promise((resolve, reject) => {
      try {
        this.ws = new WebSocket(this.url);

        this.ws.onopen = () => {
          this.reconnectAttempts = 0;
          resolve();
        };

        this.ws.onmessage = (event) => {
          try {
            const data = JSON.parse(event.data) as StreamEvent;
            this.eventHandler?.(data);
          } catch (e) {
            console.error("Failed to parse WebSocket message:", e);
          }
        };

        this.ws.onerror = (error) => {
          this.errorHandler?.(error);
          reject(error);
        };

        this.ws.onclose = (event) => {
          this.closeHandler?.(event);
          this.attemptReconnect();
        };
      } catch (error) {
        reject(error);
      }
    });
  }

  private attemptReconnect(): void {
    if (this.reconnectAttempts >= this.maxReconnectAttempts) {
      console.error("Max reconnection attempts reached");
      return;
    }

    this.reconnectAttempts++;
    const delay = Math.min(1000 * Math.pow(2, this.reconnectAttempts), 30000);

    this.reconnectTimeout = setTimeout(() => {
      console.log(`Reconnecting... (attempt ${this.reconnectAttempts})`);
      this.connect().catch(() => {
        // Will retry via onclose
      });
    }, delay);
  }

  send(message: Record<string, unknown>): void {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(message));
    } else {
      console.warn("WebSocket not connected, message not sent");
    }
  }

  startRun(agentId: string, input: string, apiKeys: Record<string, string> = {}): void {
    this.send({
      type: "start_run",
      agent_id: agentId,
      input: input,
      api_keys: apiKeys,
    });
  }

  cancelRun(runId: string): void {
    this.send({
      type: "cancel_run",
      run_id: runId,
    });
  }

  onEvent(handler: WSEventHandler): void {
    this.eventHandler = handler;
  }

  onError(handler: WSErrorHandler): void {
    this.errorHandler = handler;
  }

  onClose(handler: WSCloseHandler): void {
    this.closeHandler = handler;
  }

  disconnect(): void {
    if (this.reconnectTimeout) {
      clearTimeout(this.reconnectTimeout);
    }
    this.maxReconnectAttempts = 0; // Prevent reconnect
    this.ws?.close();
    this.ws = null;
  }

  get isConnected(): boolean {
    return this.ws?.readyState === WebSocket.OPEN;
  }
}

// Singleton instance
export const wsClient = new WebSocketClient();
