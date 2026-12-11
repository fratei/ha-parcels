/**
 * Validation of the cards' YAML configuration. Unknown keys are ignored, since
 * Home Assistant adds its own (grid_options, visibility, view_layout…).
 */
import { STRINGS } from "./strings.ts";

/**
 * How the Today and list cards look: as Home Assistant's cards, or plain,
 * for dashboards that frame their blocks themselves.
 */
export type CardAppearance = "card" | "plain";

export interface WeekCardConfig {
  type: string;
  /** undefined: the default title; "": no title. */
  title: string | undefined;
  show_archived: boolean;
}

export interface ListCardConfig {
  type: string;
  title: string | undefined;
  appearance: CardAppearance;
}

export interface ReviewCardConfig {
  type: string;
  title: string | undefined;
}

export interface TodayCardConfig {
  type: string;
  title: string | undefined;
  /** Only this person's parcels, and no one's in particular; null for everyone's. */
  person: string | null;
  /** The card hides while there's nothing today and nothing next. */
  hide_when_empty: boolean;
  appearance: CardAppearance;
}

type RawConfig = Record<string, unknown>;

function asObject(config: unknown): RawConfig {
  if (typeof config !== "object" || config === null || Array.isArray(config)) {
    throw new Error(STRINGS.configInvalid);
  }
  return config as RawConfig;
}

function title(config: RawConfig): string | undefined {
  const value = config.title;
  if (value === undefined || value === null) {
    return undefined;
  }
  if (typeof value !== "string") {
    throw new Error(STRINGS.configTitle);
  }
  return value.trim();
}

function type(config: RawConfig): string {
  return typeof config.type === "string" ? config.type : "";
}

function appearance(config: RawConfig): CardAppearance {
  const value = config.appearance ?? "card";
  if (value !== "card" && value !== "plain") {
    throw new Error(STRINGS.configAppearance);
  }
  return value;
}

export function weekCardConfig(config: unknown): WeekCardConfig {
  const raw = asObject(config);
  const showArchived = raw.show_archived ?? true;
  if (typeof showArchived !== "boolean") {
    throw new Error(STRINGS.configShowArchived);
  }
  return { type: type(raw), title: title(raw), show_archived: showArchived };
}

export function listCardConfig(config: unknown): ListCardConfig {
  const raw = asObject(config);
  return { type: type(raw), title: title(raw), appearance: appearance(raw) };
}

export function reviewCardConfig(config: unknown): ReviewCardConfig {
  const raw = asObject(config);
  return { type: type(raw), title: title(raw) };
}

const PERSON = /^person\.[a-z0-9_]+$/;

export function todayCardConfig(config: unknown): TodayCardConfig {
  const raw = asObject(config);
  const person = raw.person ?? null;
  if (person !== null && (typeof person !== "string" || !PERSON.test(person))) {
    throw new Error(STRINGS.configPerson);
  }
  const hideWhenEmpty = raw.hide_when_empty ?? true;
  if (typeof hideWhenEmpty !== "boolean") {
    throw new Error(STRINGS.configHideWhenEmpty);
  }
  return {
    type: type(raw),
    title: title(raw),
    person,
    hide_when_empty: hideWhenEmpty,
    appearance: appearance(raw),
  };
}

/** The title to show: the configured one, else the default; null for none. */
export function cardTitle(configured: string | undefined, fallback: string): string | null {
  if (configured === undefined) {
    return fallback;
  }
  return configured || null;
}
