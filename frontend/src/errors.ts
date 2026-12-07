import { STRINGS } from "./strings.ts";

/** Home Assistant puts this before the message of a service's validation error. */
const VALIDATION_PREFIX = /^Validation error:\s*/;

function withoutPrefix(message: string): string {
  return message.replace(VALIDATION_PREFIX, "").trim() || message.trim();
}

/** The message of a WebSocket or service error (`error.message`), or a readable fallback. */
export function errorMessage(error: unknown): string {
  if (typeof error === "string" && error.trim()) {
    return withoutPrefix(error);
  }
  if (error && typeof error === "object") {
    const message = (error as { message?: unknown }).message;
    if (typeof message === "string" && message.trim()) {
      return withoutPrefix(message);
    }
    const code = (error as { code?: unknown }).code;
    if (typeof code === "string" && code.trim()) {
      return code;
    }
  }
  return STRINGS.unknownError;
}
