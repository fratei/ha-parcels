/** Calls to the Parcels services and WebSocket commands. */
import type { HomeAssistant } from "./types.ts";

export const DOMAIN = "parcels";

/** Calls a `parcels.*` service; failures are thrown (not toasted) so the card can show them inline. */
export function callParcelsService(
  hass: HomeAssistant,
  service: string,
  data: Record<string, unknown>,
): Promise<unknown> {
  return hass.callService(DOMAIN, service, data, undefined, false);
}

/**
 * Calls a `parcels.*` service that answers, and returns its answer, or null
 * when it has none. Failures are thrown.
 */
export async function callParcelsServiceForResponse(
  hass: HomeAssistant,
  service: string,
  data: Record<string, unknown>,
): Promise<Record<string, unknown> | null> {
  const result = await hass.callService(DOMAIN, service, data, undefined, false, true);
  const response = (result as { response?: unknown } | null | undefined)?.response;
  return typeof response === "object" && response !== null ? (response as Record<string, unknown>) : null;
}

/**
 * Calls a `parcels.*` service that answers with `{parcel_id}` (split and merge)
 * and returns that ID, or null when the answer has none. Failures are thrown.
 */
export async function callParcelsServiceForParcel(
  hass: HomeAssistant,
  service: string,
  data: Record<string, unknown>,
): Promise<string | null> {
  const parcelId = (await callParcelsServiceForResponse(hass, service, data))?.parcel_id;
  return typeof parcelId === "string" && parcelId !== "" ? parcelId : null;
}

/** Sends a `parcels/…` WebSocket command, e.g. `callParcelsCommand(hass, "get", {parcel_id})`. */
export function callParcelsCommand<T>(
  hass: HomeAssistant,
  command: string,
  data: Record<string, unknown> = {},
): Promise<T> {
  return hass.callWS<T>({ ...data, type: `${DOMAIN}/${command}` });
}
