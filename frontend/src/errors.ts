import { STRINGS } from "./strings.ts";

/** Home Assistant puts this before the message of a service's validation error. */
const VALIDATION_PREFIX = /^Validation error:\s*/;
/** How a sentence may end; Home Assistant drops a translated message's full stop. */
const SENTENCE_END = /[.!?\u2026:;)\]"'\u201d\u2019]$/u;

function withoutPrefix(message: string): string {
  const text = message.replace(VALIDATION_PREFIX, "").trim() || message.trim();
  return SENTENCE_END.test(text) ? text : `${text}.`;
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

/** Whether an error says the parcel is someone else's private one (see websocket.py). */
export function isPrivateError(error: unknown): boolean {
  return (
    !!error &&
    typeof error === "object" &&
    (error as { translation_key?: unknown }).translation_key === "not_allowed"
  );
}
